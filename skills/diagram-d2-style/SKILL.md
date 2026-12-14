---
name: diagram-d2-style
description: Personal house style for D2 diagrams. Use when creating, restyling or re-laying out a `.d2` diagram, such as an infrastructure, network or architecture diagram.
---

# D2 house style

The look is **straight, balanced and tight**: connectors run without jogs, sibling connectors mirror each other, and boxes hug their contents.

For D2 syntax, use a `d2` skill or the D2 docs.

## Steps

1. Write the diagram with the settings and conventions below.
2. Render to a PNG outside the repo and look at it. Done when no line crosses a node, no label overlaps or is clipped, and every point under "Layout" holds.
3. Render the SVG beside the source. The SVG is the committed image. PNG previews stay out of the repo.
4. Stage the `.d2` and `.svg` by name. A `d2 --watch` run by the user may be rewriting files in the folder. Leave it running.

## Settings

Put render options in the file, so a plain `d2 in.d2 out.svg` and a `--watch` run produce the same image:

```d2
vars: {
  d2-config: {
    layout-engine: tala
    pad: 20
  }
}
```

## Conventions

| Meaning | Style |
| --- | --- |
| Our system | default theme (blue) |
| Client-provided service | group `fill: "#fff3e0"`, node `fill: "#ffe0b2"`, both `stroke: "#e65100"` |
| Client staff (`shape: person`) | `fill: "#c8e6c9"`, `stroke: "#2e7d32"` |
| Public users | `shape: person`, default blue |
| Manual or conditional path, external call | `style.stroke-dash: 4` |
| Cross-site replication or sync | `style.stroke-width: 4` |
| Load balancer | `shape: hexagon` |
| Database | `shape: cylinder` |

- Give every `person` the same `width` and `height`. Otherwise the label length squeezes the icon.
- Labels are short and state what is true. A vendor to-do such as "we integrate" or "method TBC" belongs in the accompanying notes.
- When a source connects to every node in a zone, point one connector at the zone.

## Layout

- Read left to right: production, then DR, in one row. Users go on top, client-provided services at the bottom.
- Peers in a zone sit in one row. A small standby site stacks top to bottom, centred.
- Each load balancer is centred over the zone it serves.
- Connectors from one node to two peers mirror each other.
- Zone padding is close to the gap between sibling zones' contents.

### Grid and spacers

Positioning is done with grids. A grid's outer padding equals its gap, so a large gap between nodes also pads the zone. Keep the gap small and separate nodes with invisible spacer cells:

```d2
zone: Database zone {
  grid-rows: 1
  horizontal-gap: 20
  a: db1
  mid: "" {width: 60; style.opacity: 0}
  b: db2
}
```

To centre or shift a box, wrap its row in a transparent container and size spacers on each side. `left` and `right` are reserved words, so name them `padl` and `padr`.

### Straightening connectors

TALA picks connector ports by heuristic, so a one-pixel change can add or remove a jog. After any change to size, label or spacing, look at every connector again, not only the one you edited.

When a jog or imbalance remains, search instead of nudging by hand: write a script that renders each combination of spacer widths and gaps to SVG, scores the path coordinates, and prints the best. In the SVG, each connector's `<g class>` starts with the base64 of its D2 edge ID, and its `<path class="connection">` holds the coordinates. A straight connector has no spread on one axis. Count how many renders parsed before trusting the ranking.
