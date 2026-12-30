# seedling_calculator

Counts the seedlings an area needs. The model is told never to do this arithmetic itself.

Code: `seedling_calculator` in `tools/species.py`.

## Inputs

| Name | Type | Rule | Default |
|---|---|---|---|
| `area_hectares` | number | more than 0, up to 1000 | required |
| `spacing_m` | number | 0.25 to 20 | 1 m |
| `expected_loss_percent` | number | 0 to 95 | 0 |

1 hectare = 10,000 m².

## Formula

```
planting_points = floor(area_hectares * 10000 / spacing_m^2)
seedlings       = planting_points + ceil(planting_points * loss% / 100)
```

## Examples

| Area | Spacing | Loss | Points | Seedlings |
|---|---|---|---|---|
| 0.5 ha | 1 m (default) | 0% | 5,000 | 5,000 |
| 1 ha | 2 m | 10% | 2,500 | 2,750 |

## Limits

- The 1 m default is the DENR spacing reported for *Rhizophora* plantings (Samson & Rollon, 2008, p. 7). It is used even when you ask about another species, so give your own spacing if you have one.
- The loss allowance is your own assumption, not a research figure.
- It assumes a square grid and one seedling per point.
