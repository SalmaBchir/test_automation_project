# Test case template

Copy this block into [test-cases.md](../test-cases.md), add the line to its table and to [execution-results.md](../execution-results.md).

```markdown
**ACCESS-0NN: Title in a few words.** Precondition: <account state, data, browser>.
1. <Action with the keys or the page to open>.
2. <What to look at>.
3. <...>
Expected: <observable result, with the number when it is measurable>.
```

| Field | Rule |
|---|---|
| ID | `ACCESS-` and three digits, never reused |
| Family | Keyboard and focus, Forms, Presentation, Structure, Screen reader |
| Pages | The views of the [scope](../audit-scope.md) |
| Criteria | WCAG 2.2 success criterion; RGAA 4.1.2 criterion if one exists |
| Mode | S (scripted observation) or H (human, with assistive technology) |
| Expected | Something that can be seen, heard or measured; no "works well" |
| Evidence | A folder `evidence/ACCESS-0NN/`: screenshot, measurements, accessibility tree |
