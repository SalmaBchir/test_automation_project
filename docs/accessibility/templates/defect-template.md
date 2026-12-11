# Defect template

Copy this block into [defects.md](../defects.md) and add the line to its table.

```markdown
## A11Y-0NN: Title that says what is wrong and where

- **Page:** <view(s)>
- **Test case:** ACCESS-0NN
- **Criterion:** WCAG <number> (<level>); RGAA <number>
- **Steps:** <numbered steps a stranger can follow>
- **Expected:** <what should happen>
- **Obtained:** <what happens, with the measured values>
- **Impact:** <who is affected and how>
- **Severity:** Critical | Major | Minor
- **Priority:** High | Medium | Low
- **Recommendation:** <the fix, with the markup if short>
- **Evidence:** <links to the screenshot, the measurements, the accessibility tree>
```

A finding that fails no criterion, or that depends on a tool not used, is an observation (`OBS-0NN`) in the table at the end of [defects.md](../defects.md), not a defect.
