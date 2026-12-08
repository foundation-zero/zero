use std::time::Instant;

use dashmap::DashMap;
use serde_json::Value;
use tokio::sync::broadcast;

use crate::topic_map::TopicMap;

/// How many topic updates a slow listener may fall behind before it lags.
const UPDATES_CAPACITY: usize = 1024;

struct Entry {
    value: Value,
    inserted: Instant,
    ttl_secs: u64,
}

pub struct TopicCache {
    data: DashMap<String, Entry>,
    default_ttl_secs: u64,
    per_topic_ttl: TopicMap<u64>,
    /// The topic of every insert, remove and expiry, for listeners waiting
    /// on a value.
    updates: broadcast::Sender<String>,
}

impl Entry {
    fn expired(&self) -> bool {
        self.inserted.elapsed().as_secs() >= self.ttl_secs
    }
}

impl Default for TopicCache {
    fn default() -> Self {
        Self::new()
    }
}

const EVICTION_INTERVAL: u64 = 1;

impl TopicCache {
    #[must_use]
    pub fn new() -> Self {
        Self::with_ttl(crate::config::DEFAULT_TTL_SECS, TopicMap::new())
    }

    #[must_use]
    pub fn with_ttl(default_ttl_secs: u64, per_topic_ttl: TopicMap<u64>) -> Self {
        Self {
            data: DashMap::new(),
            default_ttl_secs,
            per_topic_ttl,
            updates: broadcast::channel(UPDATES_CAPACITY).0,
        }
    }

    /// Insert or overwrite the cached payload for a topic.
    pub fn insert(&self, topic: &str, payload: Value) {
        let ttl = self.per_topic_ttl.get(topic);
        self.data.insert(
            topic.to_string(),
            Entry {
                value: payload,
                inserted: Instant::now(),
                ttl_secs: *ttl.unwrap_or(&self.default_ttl_secs),
            },
        );
        let _ = self.updates.send(topic.to_string());
    }

    /// Forget the cached payload for a topic.
    pub fn remove(&self, topic: &str) {
        self.data.remove(topic);
        let _ = self.updates.send(topic.to_string());
    }

    /// Listen for the topics of inserts, removes and expiries after this
    /// call.
    #[must_use]
    pub fn updates(&self) -> broadcast::Receiver<String> {
        self.updates.subscribe()
    }

    /// Get the full cached payload for a topic, or `None` if missing or expired.
    #[must_use]
    pub fn get(&self, topic: &str) -> Option<Value> {
        let entry = self.get_entry_if_fresh(topic)?;
        Some(entry.value.clone())
    }

    /// Borrow the live entry for `topic`, or `None` when its TTL has
    /// elapsed. Only [`TopicCache::evict_expired`] forgets it.
    fn get_entry_if_fresh(
        &self,
        topic: &str,
    ) -> Option<dashmap::mapref::one::Ref<'_, String, Entry>> {
        self.data.get(topic).filter(|entry| !entry.expired())
    }

    /// Remove all expired entries, and tell the listeners about each.
    pub fn evict_expired(&self) {
        let to_remove: Vec<String> = self
            .data
            .iter()
            .filter(|e| e.value().expired())
            .map(|e| e.key().clone())
            .collect();
        for topic in to_remove {
            // Only while still expired: a message that came in since stays.
            if self
                .data
                .remove_if(&topic, |_, entry| entry.expired())
                .is_some()
            {
                let _ = self.updates.send(topic);
            }
        }
    }
}

/// Evict expired entries from the cache periodically.
pub fn spawn_eviction(cache: std::sync::Arc<TopicCache>) {
    tokio::spawn(async move {
        let mut interval = tokio::time::interval(std::time::Duration::from_secs(EVICTION_INTERVAL));
        loop {
            interval.tick().await;
            cache.evict_expired();
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use tokio::sync::broadcast::error::TryRecvError;

    #[test_log::test]
    fn test_from_definitions_collects_overrides() {
        let mut topic_map = TopicMap::new();
        topic_map.insert_with_replace("default/ttl".to_string(), 300);
        topic_map.insert_with_replace("custom/ttl".to_string(), 0);
        topic_map.insert_with_replace("power-tags/+/+".to_string(), 0);

        let cache = TopicCache::with_ttl(300, topic_map);

        cache.insert("default/ttl", json!(1));
        cache.insert("custom/ttl", json!(1));
        cache.insert("power-tags/a/b", json!(1));
        std::thread::sleep(std::time::Duration::from_millis(10));

        assert!(cache.get("default/ttl").is_some());
        assert!(cache.get("custom/ttl").is_none());
        assert!(cache.get("power-tags/a/b").is_none());
    }

    #[test_log::test]
    fn test_insert_and_get() {
        let cache = TopicCache::new();
        let payload = json!({"celsius": 23.5, "ok": true});
        cache.insert("test/topic", payload.clone());

        let got = cache.get("test/topic").unwrap();
        assert_eq!(got, payload);
    }

    #[test_log::test]
    fn test_get_missing() {
        let cache = TopicCache::new();
        assert!(cache.get("nonexistent").is_none());
    }

    #[test_log::test]
    fn test_overwrite() {
        let cache = TopicCache::new();
        cache.insert("test/topic", json!({"v": 1}));
        cache.insert("test/topic", json!({"v": 2}));

        assert_eq!(cache.get("test/topic").unwrap(), json!({"v": 2}));
    }

    #[test_log::test]
    fn test_insert_null_payload_is_stored() {
        let cache = TopicCache::new();
        cache.insert("test/topic", serde_json::Value::Null);

        assert_eq!(cache.get("test/topic").unwrap(), serde_json::Value::Null);
    }

    #[test_log::test]
    fn test_remove() {
        let cache = TopicCache::new();
        cache.insert("test/topic", json!({"v": 1}));
        cache.remove("test/topic");

        assert!(cache.get("test/topic").is_none());
    }

    #[test_log::test]
    fn test_insert_and_remove_send_their_update() {
        let cache = TopicCache::new();
        let mut updates = cache.updates();
        cache.insert("test/topic", json!({"v": 1}));
        cache.remove("test/topic");

        assert_eq!(updates.try_recv(), Ok("test/topic".to_string()));
        assert_eq!(updates.try_recv(), Ok("test/topic".to_string()));
        assert_eq!(updates.try_recv(), Err(TryRecvError::Empty));
    }

    #[test_log::test]
    fn test_only_the_sweep_sends_an_expiry_update() {
        let cache = TopicCache::with_ttl(0, TopicMap::new());
        cache.insert("expired", json!(1));
        let mut updates = cache.updates();
        std::thread::sleep(std::time::Duration::from_millis(10));

        assert!(cache.get("expired").is_none());
        assert_eq!(updates.try_recv(), Err(TryRecvError::Empty));
        cache.evict_expired();
        cache.evict_expired();
        assert_eq!(updates.try_recv(), Ok("expired".to_string()));
        assert_eq!(updates.try_recv(), Err(TryRecvError::Empty));
    }

    #[test_log::test]
    fn test_expires_returns_none() {
        let cache = TopicCache::with_ttl(0, TopicMap::new());
        cache.insert("test/topic", json!({"v": 1}));
        std::thread::sleep(std::time::Duration::from_millis(10));
        assert!(cache.get("test/topic").is_none());
    }

    #[test_log::test]
    fn test_per_topic_ttl_overrides_default() {
        let mut per_topic = TopicMap::new();
        per_topic.insert_with_replace("fast".to_string(), 0);
        let cache = TopicCache::with_ttl(60, per_topic);
        cache.insert("fast", json!(1));
        cache.insert("slow", json!(2));
        std::thread::sleep(std::time::Duration::from_millis(10));
        assert!(cache.get("fast").is_none());
        assert!(cache.get("slow").is_some());
    }

    #[test_log::test]
    fn test_group_pattern_ttl_overrides_default_insert_and_evicted() {
        let mut per_topic = TopicMap::new();
        per_topic.insert_with_replace("power-tags/+/+".to_string(), 0);
        per_topic.insert_with_replace("logs/#".to_string(), 0);
        let cache = TopicCache::with_ttl(60, per_topic);
        cache.insert("power-tags/10P1/slug", json!(1));
        cache.insert("logs/a/b", json!(1));
        cache.insert("other/topic", json!(1));
        std::thread::sleep(std::time::Duration::from_millis(10));
        assert!(cache.get("power-tags/10P1/slug").is_none());
        assert!(cache.get("logs/a/b").is_none());
        // Exact-match keys still win over patterns for the same topic
        assert!(cache.get("other/topic").is_some());
    }

    #[test_log::test]
    fn test_evict_expired() {
        let cache = TopicCache::with_ttl(0, TopicMap::new());
        cache.insert("a", json!(1));
        cache.insert("b", json!(2));
        std::thread::sleep(std::time::Duration::from_millis(10));
        cache.evict_expired();
        assert!(cache.get("a").is_none());
        assert!(cache.get("b").is_none());
    }
}
