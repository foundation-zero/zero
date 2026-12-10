{{- define "vector-config.config" -}}
{{- $config := .root.Files.Get (printf "config-%s.yaml" .instance) -}}
{{- if not .root.Values.allowUnconfinedTemplateResolution -}}
{{- $config = regexReplaceAll "(?m)^[ \\t]*dangerously_allow_unconfined_template_resolution:.*(\\r?\\n|$)" $config "" -}}
{{- end -}}
{{- $config -}}
{{- end -}}
