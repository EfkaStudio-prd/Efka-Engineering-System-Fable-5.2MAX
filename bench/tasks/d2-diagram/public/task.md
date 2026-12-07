# Goal
Create a clear, production-quality SVG architecture diagram for the Bengkel Rupa CNC job pipeline.

# Inputs
Read `input/system.md`. It defines nine required nodes, twelve directed edges, the four edge labels, and the exact output contract.

# Deliverables
Write exactly one standalone file named `diagram.svg`.

# Requirements
1. Include every node from the input with its exact ID and exact label: Order intake, Design, DXF clean, CAM, G-code check, Machine, Quality control, Delivery, and Orchestrator.
2. Include all twelve directed edges from the input, with the exact `FROM->TO` endpoint IDs. The four labels `brief`, `approve`, `schedule`, and `notify` must appear as visible text.
3. Represent each node as a `<g data-node="ID">` containing one visible shape and its node `<text>` label.
4. Represent each edge as an element with `data-edge="FROM->TO"` and give every edge an arrowhead using `marker-end`.
5. Include a positive `viewBox`, a non-empty `<title>`, and a non-empty `<desc>`.
6. Keep the SVG standalone: do not reference external files, remote assets, scripts, or fonts.
7. Use a font size of at least 12px for all diagram labels.
8. Arrange the nine nodes without overlap in a readable left-to-right layout on a grid. Use stable, readable geometry suitable for review.
9. Make every node label fit inside its node.
10. Keep all node shapes and label geometry inside the viewBox.
11. Ensure no edge passes through a node that is not its endpoint.

# Limits
Work only inside the supplied task folder. Use no internet and do not install packages. The only deliverable is `diagram.svg`.
