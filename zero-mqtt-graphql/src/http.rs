use async_graphql::{dynamic::Schema, http::GraphiQLSource, parser::types::OperationType};
use async_graphql_axum::{GraphQLRequest, GraphQLResponse, GraphQLSubscription};
use axum::{
    Router,
    extract::Extension,
    http::{HeaderValue, Method, StatusCode, header},
    response::{Html, IntoResponse, Response},
    routing::get,
};
use tower_http::cors::{Any, CorsLayer};
use tracing::warn;

const GRAPHQL_PATH: &str = "/graphql";
const SUBSCRIPTION_PATH: &str = "/graphql/ws";
const HEALTH_PATH: &str = "/health";

/// Build the axum Router for HTTP endpoints.
pub fn router(schema: Schema) -> Router {
    let cors = CorsLayer::new()
        .allow_origin(Any)
        .allow_methods(Any)
        .allow_headers(Any)
        .expose_headers(Any);

    Router::new()
        .route("/", get(graphql_playground))
        .route(GRAPHQL_PATH, get(graphql_handler).post(graphql_handler))
        .route_service(SUBSCRIPTION_PATH, GraphQLSubscription::new(schema.clone()))
        .route(HEALTH_PATH, get(health))
        .layer(cors)
        .layer(Extension(schema))
}

async fn graphql_handler(
    Extension(schema): Extension<Schema>,
    method: Method,
    request: GraphQLRequest,
) -> Response {
    let mut request = request.into_inner();
    let is_post = method == Method::POST;
    // Only a POST may publish to MQTT: a link or a prefetch sends a GET.
    if !is_post && has_mutation(&mut request) {
        return (StatusCode::METHOD_NOT_ALLOWED, [(header::ALLOW, "POST")]).into_response();
    }
    let response = schema.execute(request).await;
    if response.is_err() {
        warn!(error = ?response.errors, "GraphQL errors");
    }
    let mut response = GraphQLResponse::from(response).into_response();
    // A GET answer may be cached by default, but it holds live values.
    if !is_post {
        response
            .headers_mut()
            .insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    }
    response
}

/// Whether the document holds a mutation, whichever operation the request
/// selects.
fn has_mutation(request: &mut async_graphql::Request) -> bool {
    request.parsed_query().is_ok_and(|document| {
        document
            .operations
            .iter()
            .any(|(_, operation)| operation.node.ty == OperationType::Mutation)
    })
}

/// URLs the async-graphql GraphiQL page leaves unpinned, pinned to match its
/// `graphiql@5.2.2`; esm.sh would otherwise serve the latest of each, such as
/// the stylesheet of graphiql 6.
const GRAPHIQL_PINS: [(&str, &str); 5] = [
    (
        "esm.sh/graphiql/dist/style.css",
        "esm.sh/graphiql@5.2.2/dist/style.css",
    ),
    (
        "esm.sh/@graphiql/plugin-explorer/dist/style.css",
        "esm.sh/@graphiql/plugin-explorer@5.1.3/dist/style.css",
    ),
    ("esm.sh/@graphiql/react?", "esm.sh/@graphiql/react@0.37.7?"),
    (
        "esm.sh/@graphiql/plugin-explorer?",
        "esm.sh/@graphiql/plugin-explorer@5.1.3?",
    ),
    // `@graphiql/react` 0.37 needs toolkit `^0.12.1`.
    (
        "esm.sh/@graphiql/toolkit?",
        "esm.sh/@graphiql/toolkit@0.12.1?",
    ),
];

async fn graphql_playground() -> Html<String> {
    let page = GraphiQLSource::build()
        .endpoint(GRAPHQL_PATH)
        .subscription_endpoint(SUBSCRIPTION_PATH)
        .finish();
    Html(
        GRAPHIQL_PINS
            .iter()
            .fold(page, |page, (from, to)| page.replace(from, to)),
    )
}

/// Liveness probe. Deliberately does not touch the MQTT connection: a
/// temporarily disconnected broker should not fail readiness here.
async fn health() -> &'static str {
    "OK"
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::http::router;
    use async_graphql::Value;
    use async_graphql::dynamic::{
        Field, FieldFuture, FieldValue, InputValue, Object, Subscription, SubscriptionField,
        SubscriptionFieldFuture, TypeRef,
    };
    use async_graphql::futures_util::{SinkExt, StreamExt, stream};
    use axum::body::Body;
    use axum::http::{HeaderMap, HeaderValue, Request, StatusCode};
    use serde_json::{Value as JsonValue, json};
    use std::sync::Arc;
    use std::sync::atomic::{AtomicBool, Ordering};
    use tokio::net::TcpStream;
    use tokio_tungstenite::tungstenite::{Message, client::IntoClientRequest};
    use tokio_tungstenite::{MaybeTlsStream, WebSocketStream};
    use tower::ServiceExt;

    /// A schema with the query `echo(value)` and the mutation `set`, which
    /// raises `published`.
    fn schema(published: &Arc<AtomicBool>) -> Schema {
        let published = published.clone();
        let echo = Field::new("echo", TypeRef::named(TypeRef::STRING), |ctx| {
            FieldFuture::new(async move {
                let value = ctx.args.try_get("value")?.string()?.to_owned();
                Ok(Some(Value::from(value)))
            })
        })
        .argument(InputValue::new("value", TypeRef::named_nn(TypeRef::STRING)));
        let set = Field::new("set", TypeRef::named(TypeRef::BOOLEAN), move |_| {
            let published = published.clone();
            FieldFuture::new(async move {
                published.store(true, Ordering::SeqCst);
                Ok(Some(Value::from(true)))
            })
        });
        Schema::build("Query", Some("Mutation"), None)
            .register(Object::new("Query").field(echo))
            .register(Object::new("Mutation").field(set))
            .finish()
            .unwrap()
    }

    /// The status, headers and body the API answers `request` with.
    async fn answer(schema: Schema, request: Request<Body>) -> (StatusCode, HeaderMap, String) {
        let response = router(schema).oneshot(request).await.unwrap();
        let status = response.status();
        let headers = response.headers().clone();
        let body = axum::body::to_bytes(response.into_body(), usize::MAX)
            .await
            .unwrap();
        (status, headers, String::from_utf8(body.to_vec()).unwrap())
    }

    fn get_request(uri: &str) -> Request<Body> {
        Request::builder().uri(uri).body(Body::empty()).unwrap()
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_over_get() {
        let published = Arc::new(AtomicBool::new(false));

        // {echo(value:"hi")}
        let request = get_request(&format!(
            "{GRAPHQL_PATH}?query=%7Becho(value%3A%22hi%22)%7D"
        ));
        let (status, headers, body) = answer(schema(&published), request).await;

        assert_eq!(status, StatusCode::OK);
        assert_eq!(headers[header::CACHE_CONTROL], "no-store");
        assert_eq!(body, r#"{"data":{"echo":"hi"}}"#);
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_with_variables_over_get() {
        let published = Arc::new(AtomicBool::new(false));

        // query($value:String!){echo(value:$value)} with {"value":"hi"}
        let request = get_request(&format!(
            "{GRAPHQL_PATH}?query=query(%24value%3AString!)%7Becho(value%3A%24value)%7D\
             &variables=%7B%22value%22%3A%22hi%22%7D",
        ));
        let (status, headers, body) = answer(schema(&published), request).await;

        assert_eq!(status, StatusCode::OK);
        assert_eq!(headers[header::CACHE_CONTROL], "no-store");
        assert_eq!(body, r#"{"data":{"echo":"hi"}}"#);
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_mutation_over_get_is_refused() {
        let published = Arc::new(AtomicBool::new(false));

        let request = get_request(&format!("{GRAPHQL_PATH}?query=mutation%7Bset%7D"));
        let (status, headers, _) = answer(schema(&published), request).await;

        assert_eq!(status, StatusCode::METHOD_NOT_ALLOWED);
        assert_eq!(headers[header::ALLOW], "POST");
        assert!(!published.load(Ordering::SeqCst));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_mutation_over_post() {
        let published = Arc::new(AtomicBool::new(false));

        let request = Request::post(GRAPHQL_PATH)
            .header("content-type", "application/json")
            .body(Body::from(r#"{"query":"mutation{set}"}"#))
            .unwrap();
        let (status, _, body) = answer(schema(&published), request).await;

        assert_eq!(status, StatusCode::OK);
        assert_eq!(body, r#"{"data":{"set":true}}"#);
        assert!(published.load(Ordering::SeqCst));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_health_endpoint() {
        let basic_schema = Schema::build("query", None, None)
            .register(Object::new("query").field(Field::new(
                "test",
                TypeRef::named(TypeRef::BOOLEAN),
                |_| FieldFuture::from_value(None),
            )))
            .finish()
            .unwrap();
        let app = router(basic_schema);

        let response = app
            .oneshot(
                axum::http::Request::builder()
                    .uri(HEALTH_PATH)
                    .body(axum::body::Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();

        assert_eq!(response.status(), StatusCode::OK);
    }

    /// The package an esm.sh URL loads, with its version if it has one:
    /// `@graphiql/react@0.37.7` for
    /// `@graphiql/react@0.37.7?standalone&external=react`.
    fn esm_package(url_path: &str) -> String {
        let end = url_path.find(['?', '"', '\'']).unwrap_or(url_path.len());
        // A scoped package spans two path segments.
        let segments = if url_path.starts_with('@') { 2 } else { 1 };
        url_path[..end]
            .split('/')
            .take(segments)
            .collect::<Vec<_>>()
            .join("/")
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_playground_pins_every_esm_sh_package() {
        let Html(page) = graphql_playground().await;

        let unpinned: Vec<String> = page
            .split("https://esm.sh/")
            .skip(1)
            .map(esm_package)
            .filter(|package| !package.trim_start_matches('@').contains('@'))
            .collect();
        assert!(
            unpinned.is_empty(),
            "unpinned esm.sh packages: {unpinned:?}"
        );
    }

    type Socket = WebSocketStream<MaybeTlsStream<TcpStream>>;

    async fn send(socket: &mut Socket, message: JsonValue) {
        socket
            .send(Message::text(message.to_string()))
            .await
            .unwrap();
    }

    async fn receive(socket: &mut Socket) -> JsonValue {
        let message = socket.next().await.unwrap().unwrap();
        serde_json::from_str(message.to_text().unwrap()).unwrap()
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_subscription_over_websocket() {
        let schema = Schema::build("Query", None, Some("Subscription"))
            .register(Object::new("Query").field(Field::new(
                "test",
                TypeRef::named(TypeRef::BOOLEAN),
                |_| FieldFuture::from_value(None),
            )))
            .register(
                Subscription::new("Subscription").field(SubscriptionField::new(
                    "count",
                    TypeRef::named_nn(TypeRef::INT),
                    |_| {
                        SubscriptionFieldFuture::new(async {
                            Ok(stream::iter([1, 2]).map(|n| Ok(FieldValue::value(n))))
                        })
                    },
                )),
            )
            .finish()
            .unwrap();
        let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
        let address = listener.local_addr().unwrap();
        tokio::spawn(async move { axum::serve(listener, router(schema)).await });

        let mut request = format!("ws://{address}{SUBSCRIPTION_PATH}")
            .into_client_request()
            .unwrap();
        request.headers_mut().insert(
            "Sec-WebSocket-Protocol",
            HeaderValue::from_static("graphql-transport-ws"),
        );
        let (mut socket, _) = tokio_tungstenite::connect_async(request).await.unwrap();

        send(&mut socket, json!({"type": "connection_init"})).await;
        assert_eq!(receive(&mut socket).await["type"], json!("connection_ack"));
        send(
            &mut socket,
            json!({"type": "subscribe", "id": "1", "payload": {"query": "subscription { count }"}}),
        )
        .await;
        for count in [1, 2] {
            assert_eq!(
                receive(&mut socket).await,
                json!({"type": "next", "id": "1", "payload": {"data": {"count": count}}})
            );
        }
        assert_eq!(
            receive(&mut socket).await,
            json!({"type": "complete", "id": "1"})
        );
    }
}
