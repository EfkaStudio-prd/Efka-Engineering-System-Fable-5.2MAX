# Bengkel Rupa CNC: alur produksi signage

Gambarkan alur kiri-ke-kanan untuk pekerjaan CNC. Order masuk melalui order intake lalu melewati design, pembersihan DXF, CAM, pemeriksaan G-code, machine, quality control, dan delivery. Sebuah orchestrator di bawah jalur utama mengoordinasikan persetujuan, penjadwalan, dan notifikasi. Diagram harus menunjukkan semua alur pada tabel di bawah; panah mengarah dari `from` ke `to`.

## Nodes

| id | label |
| --- | --- |
| order_intake | Order intake |
| design | Design |
| dxf_clean | DXF clean |
| cam | CAM |
| gcode_check | G-code check |
| machine | Machine |
| quality_control | Quality control |
| delivery | Delivery |
| orchestrator | Orchestrator |

## Directed edges

| from | to | label |
| --- | --- | --- |
| order_intake | design | |
| design | dxf_clean | |
| dxf_clean | cam | |
| cam | gcode_check | |
| gcode_check | machine | |
| machine | quality_control | |
| quality_control | delivery | |
| order_intake | orchestrator | brief |
| orchestrator | design | approve |
| orchestrator | cam | schedule |
| orchestrator | quality_control | notify |
| orchestrator | machine | |

# Output contract

Write exactly `diagram.svg`. It must be a standalone SVG with no external references. Every node must be a `<g data-node="ID">` containing exactly one visible shape and its node `<text>` label. Every directed edge must be represented by an element with `data-edge="FROM->TO"`; use all 12 IDs exactly. Include a positive `viewBox`, non-empty `<title>`, and non-empty `<desc>`. Use arrowheads on every edge with `marker-end`. Use text of at least 12px for all labels. The nine nodes must not overlap, every node label must fit inside its node, all geometry must stay inside the viewBox, and no edge may pass through a non-endpoint node. The four labels `brief`, `approve`, `schedule`, and `notify` must appear as visible text.
