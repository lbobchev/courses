package fileservice

import (
	"strings"
	"text/template"
)

// TODO(5): use html/template so that each value is encoded for its context.
var pageTemplate = template.Must(template.New("page").Parse(
	`<h1>{{.Title}}</h1><ul>{{range .Items}}<li><a href="/files/{{.}}">{{.}}</a></li>{{end}}</ul>`))

func RenderPage(title string, items []string) (string, error) {
	var b strings.Builder
	data := struct {
		Title string
		Items []string
	}{title, items}
	if err := pageTemplate.Execute(&b, data); err != nil {
		return "", err
	}
	return b.String(), nil
}
