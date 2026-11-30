/*
 * Drops the views in the target schema that no dbt model builds any more: dbt replaces the views it builds but
 * never removes one whose model was deleted or renamed. Run after `dbt build`, so a failed build drops nothing:
 *
 *   dbt run-operation drop_orphan_views                          # drops them
 *   dbt run-operation drop_orphan_views --args '{dry_run: true}' # only lists them
 *
 * Every view in the schema without a model counts as an orphan, also one made by hand.
 */

{% macro drop_orphan_views(dry_run=false) %}

    {% set models = [] %}
    {% for node in graph.nodes.values() if node.resource_type == 'model' and node.schema == target.schema %}
        {% do models.append(node.alias) %}
    {% endfor %}

    {% set query %}
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = '{{ target.schema }}' AND table_type = 'VIEW'
        ORDER BY table_name
    {% endset %}

    {% set orphans = run_query(query).columns[0].values() | reject('in', models) | list %}

    {% if not orphans %}
        {% do log('No orphan views in ' ~ target.schema, info=true) %}
    {% endif %}

    {% for view in orphans %}
        {% set relation = adapter.quote(target.schema) ~ '.' ~ adapter.quote(view) %}
        {% if dry_run %}
            {% do log('Would drop ' ~ relation, info=true) %}
        {% else %}
            {% do run_query('DROP VIEW IF EXISTS ' ~ relation) %}
            {% do log('Dropped ' ~ relation, info=true) %}
        {% endif %}
    {% endfor %}

{% endmacro %}
