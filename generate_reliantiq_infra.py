#!/usr/bin/env python3
"""Generate Reliantiq-infra dashboard YAML for CPU, memory, disk space, and network."""

from pathlib import Path

HOST_CHARTS = [
    ("CPU", [
        ("dt.host.cpu.usage", "CPU usage %", "avg", "host"),
        ("dt.host.cpu.idle", "CPU idle %", "avg", "host"),
        ("dt.host.cpu.system", "CPU system %", "avg", "host"),
        ("dt.host.cpu.user", "CPU user %", "avg", "host"),
        ("dt.host.cpu.iowait", "CPU I/O wait %", "avg", "host"),
        ("dt.host.cpu.steal", "CPU steal %", "avg", "host"),
        ("dt.host.cpu.other", "CPU other %", "avg", "host"),
        ("dt.host.cpu.load", "CPU load (1 min)", "avg", "host"),
        ("dt.host.cpu.load5m", "CPU load (5 min)", "avg", "host"),
        ("dt.host.cpu.load15m", "CPU load (15 min)", "avg", "host"),
    ]),
    ("Memory", [
        ("dt.host.memory.usage", "Memory usage %", "avg", "host"),
        ("dt.host.memory.used", "Memory used bytes", "avg", "host"),
        ("dt.host.memory.avail.percent", "Memory available %", "avg", "host"),
        ("dt.host.memory.avail.bytes", "Memory available bytes", "avg", "host"),
        ("dt.host.memory.recl", "Reclaimable memory", "avg", "host"),
        ("dt.host.memory.avail.pfps", "Memory page faults", "avg", "host"),
        ("dt.host.memory.kernel", "Kernel memory", "avg", "host"),
        ("dt.host.memory.swap.used", "Swap used", "avg", "host"),
        ("dt.host.memory.swap.avail", "Swap available", "avg", "host"),
        ("dt.host.memory.swap.total", "Swap total", "avg", "host"),
    ]),
    ("Disk space", [
        ("dt.host.disk.used.percent", "Disk used %", "avg", "disk"),
        ("dt.host.disk.free", "Disk free %", "avg", "disk"),
        ("dt.host.disk.used", "Disk used bytes", "avg", "disk"),
        ("dt.host.disk.avail", "Disk available bytes", "avg", "disk"),
        ("dt.host.disk.inodes_avail", "Disk inodes available %", "avg", "disk"),
        ("dt.host.disk.inodes_total", "Disk inodes total", "avg", "disk"),
    ]),
    ("Network performance", [
        ("dt.host.net.nic.bytes_rx", "NIC bytes received", "avg", "host"),
        ("dt.host.net.nic.bytes_tx", "NIC bytes sent", "avg", "host"),
        ("dt.host.net.nic.packets.rx", "NIC packets received", "avg", "host"),
        ("dt.host.net.nic.packets.tx", "NIC packets sent", "avg", "host"),
        ("dt.host.net.nic.packets.dropped_rx", "NIC packets dropped in", "sum", "host"),
        ("dt.host.net.nic.packets.dropped_tx", "NIC packets dropped out", "sum", "host"),
        ("dt.host.net.nic.packets.errors_rx", "NIC receive errors", "sum", "host"),
        ("dt.host.net.nic.packets.errors_tx", "NIC send errors", "sum", "host"),
        ("dt.host.net.nic.link_util_rx", "NIC receive utilization", "avg", "host"),
        ("dt.host.net.nic.link_util_tx", "NIC send utilization", "avg", "host"),
    ]),
]


def yaml_escape(s: str) -> str:
    return s.replace('"', '\\"')


def indent_query(query: str) -> str:
    return "\n".join("        " + line if line else "" for line in query.strip().splitlines())


def data_tile(title, query, visualization, extra_settings=""):
    return f"""      title: "{yaml_escape(title)}"
      type: data
      query: |
{indent_query(query)}
      visualization: {visualization}
      visualizationSettings:
        autoSelectVisualization: false
{extra_settings}      davis:
        enabled: false
        davisVisualization:
          isAvailable: true
"""


def line_settings(label: str) -> str:
    return f"""        chartSettings:
          legend:
            position: bottom
            showLegend: true
        axes:
          yAxis:
            label: "{yaml_escape(label)}"
"""


def table_settings() -> str:
    return """        table:
          linewrapEnabled: true
"""


def kpi_settings(label: str, field: str) -> str:
    return f"""        singleValue:
          showLabel: true
          label: "{yaml_escape(label)}"
          recordField: {field}
"""


tiles = {}
layouts = {}
n = 1
y = 0


def add_tile(tile_yaml, x, yy, w, h):
    global n
    key = str(n)
    tiles[key] = tile_yaml
    layouts[key] = (x, yy, w, h)
    n += 1


def add_markdown(content, x, yy, w, h):
    add_tile(
        f'''      title: ""
      type: markdown
      content: "{content}"
''',
        x, yy, w, h,
    )


add_markdown(
    "## Reliantiq-infra\\nCPU, memory, disk space, and network performance for hosts in this tenant.",
    0, y, 24, 3,
)
y += 3

kpis = [
    ("Avg CPU %", "cpu", "timeseries cpu = avg(dt.host.cpu.usage), from:now()-2h\n| fieldsAdd cpu = arrayAvg(cpu)\n| summarize cpu = avg(cpu)"),
    ("Avg memory %", "mem", "timeseries mem = avg(dt.host.memory.usage), from:now()-2h\n| fieldsAdd mem = arrayAvg(mem)\n| summarize mem = avg(mem)"),
    ("Avg disk used %", "disk", "timeseries disk = avg(dt.host.disk.used.percent), from:now()-2h\n| fieldsAdd disk = arrayAvg(disk)\n| summarize disk = avg(disk)"),
    ("Avg NIC receive B/s", "rx", "timeseries rx = avg(dt.host.net.nic.bytes_rx), from:now()-2h\n| fieldsAdd rx = arrayAvg(rx)\n| summarize rx = avg(rx)"),
]
for i, (label, field, query) in enumerate(kpis):
    add_tile(data_tile(label, query, "singleValue", kpi_settings(label, field)), i * 6, y, 6, 4)
y += 4

add_markdown("## CPU", 0, y, 24, 2)
y += 2
add_tile(
    data_tile(
        "CPU by host",
        """timeseries { cpu = avg(dt.host.cpu.usage), idle = avg(dt.host.cpu.idle), system = avg(dt.host.cpu.system), user = avg(dt.host.cpu.user) }, by:{dt.smartscape.host}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), cpu = arrayAvg(cpu), idle = arrayAvg(idle), system = arrayAvg(system), user = arrayAvg(user)
| fields hostName, cpu, idle, system, user
| sort cpu desc""",
        "table",
        table_settings(),
    ),
    0, y, 24, 6,
)
y += 6
add_tile(
    data_tile(
        "Linux CPU detail",
        """timeseries { iowait = avg(dt.host.cpu.iowait), steal = avg(dt.host.cpu.steal), other = avg(dt.host.cpu.other), load = avg(dt.host.cpu.load), load5m = avg(dt.host.cpu.load5m), load15m = avg(dt.host.cpu.load15m) }, by:{dt.smartscape.host}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), iowait = arrayAvg(iowait), steal = arrayAvg(steal), other = arrayAvg(other), load = arrayAvg(load), load5m = arrayAvg(load5m), load15m = arrayAvg(load15m)
| fields hostName, iowait, steal, other, load, load5m, load15m""",
        "table",
        table_settings(),
    ),
    0, y, 24, 5,
)
y += 5

def add_chart_section(metrics):
    global y
    for i, (key, title, agg, split) in enumerate(metrics):
        if split == "disk":
            query = f"""timeseries value = {agg}({key}), by:{{dt.smartscape.host, dt.smartscape.disk}}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), diskName = getNodeName(dt.smartscape.disk)"""
        else:
            query = f"""timeseries value = {agg}({key}), by:{{dt.smartscape.host}}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host)"""
        col = i % 2
        if col == 0 and i > 0:
            y += 6
        add_tile(data_tile(f"{title} ({key})", query, "lineChart", line_settings(title)), col * 12, y, 12, 6)
    y += 6


add_chart_section(HOST_CHARTS[0][1])

add_markdown("## Memory", 0, y, 24, 2)
y += 2
add_tile(
    data_tile(
        "Memory by host",
        """timeseries { usage = avg(dt.host.memory.usage), used = avg(dt.host.memory.used), avail_pct = avg(dt.host.memory.avail.percent), avail = avg(dt.host.memory.avail.bytes), swap_used = avg(dt.host.memory.swap.used) }, by:{dt.smartscape.host}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), usage = arrayAvg(usage), used = arrayAvg(used), avail_pct = arrayAvg(avail_pct), avail = arrayAvg(avail), swap_used = arrayAvg(swap_used)
| fields hostName, usage, used, avail_pct, avail, swap_used
| sort usage desc""",
        "table",
        table_settings(),
    ),
    0, y, 24, 6,
)
y += 6
add_chart_section(HOST_CHARTS[1][1])

add_markdown("## Disk space", 0, y, 24, 2)
y += 2
add_tile(
    data_tile(
        "Disk space by volume",
        """timeseries { used_pct = avg(dt.host.disk.used.percent), free = avg(dt.host.disk.free), used = avg(dt.host.disk.used), avail = avg(dt.host.disk.avail) }, by:{dt.smartscape.host, dt.smartscape.disk}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), diskName = getNodeName(dt.smartscape.disk), used_pct = arrayAvg(used_pct), free = arrayAvg(free), used = arrayAvg(used), avail = arrayAvg(avail)
| fields hostName, diskName, used_pct, free, used, avail
| sort used_pct desc""",
        "table",
        table_settings(),
    ),
    0, y, 24, 6,
)
y += 6
add_chart_section(HOST_CHARTS[2][1])

add_markdown("## Network performance", 0, y, 24, 2)
y += 2
add_tile(
    data_tile(
        "Network by host",
        """timeseries { rx = avg(dt.host.net.nic.bytes_rx), tx = avg(dt.host.net.nic.bytes_tx), pkt_rx = avg(dt.host.net.nic.packets.rx), pkt_tx = avg(dt.host.net.nic.packets.tx), drop_rx = sum(dt.host.net.nic.packets.dropped_rx), drop_tx = sum(dt.host.net.nic.packets.dropped_tx), err_rx = sum(dt.host.net.nic.packets.errors_rx), err_tx = sum(dt.host.net.nic.packets.errors_tx) }, by:{dt.smartscape.host}, from:now()-2h
| fieldsAdd hostName = getNodeName(dt.smartscape.host), rx = arrayAvg(rx), tx = arrayAvg(tx), pkt_rx = arrayAvg(pkt_rx), pkt_tx = arrayAvg(pkt_tx), drop_rx = arraySum(drop_rx), drop_tx = arraySum(drop_tx), err_rx = arraySum(err_rx), err_tx = arraySum(err_tx)
| fields hostName, rx, tx, pkt_rx, pkt_tx, drop_rx, drop_tx, err_rx, err_tx""",
        "table",
        table_settings(),
    ),
    0, y, 24, 6,
)
y += 6
add_chart_section(HOST_CHARTS[3][1])

lines = [
    "id: 268db449-b56f-4698-a690-8d4385ec269b",
    'name: "Reliantiq-infra"',
    "type: dashboard",
    "content:",
    "  annotations: []",
    "  importedWithCode: false",
    "  settings:",
    "    defaultTimeframe:",
    "      enabled: true",
    "      value:",
    "        from: now()-2h",
    "        to: now()",
    "  layouts:",
]
for key, (x, yy, w, h) in layouts.items():
    lines.append(f'    "{key}":')
    lines.append(f"      x: {x}")
    lines.append(f'      "y": {yy}')
    lines.append(f"      w: {w}")
    lines.append(f"      h: {h}")
lines.append("  tiles:")
for key, body in tiles.items():
    lines.append(f'    "{key}":')
    lines.append(body.rstrip())

out = Path("/Users/sreenandigam/Desktop/ReliantIQ-Observability/Reliantiq-infra.yaml")
out.write_text("\n".join(lines) + "\n")
print(f"wrote {out} tiles={len(tiles)}")
