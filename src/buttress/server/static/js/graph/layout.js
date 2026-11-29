/**
 * 2D Multi-Container Architecture Graph Layout Engine.
 * Supports grouping by Auto Subpackage, Root Package, Stability Tier, or Dependency Depth
 * so large single-package repos organize cleanly into separate landscape containers.
 */

export function detectSubpackageSplitRoots(nodes) {
  const pkgCounts = new Map();
  const subpkgSets = new Map();
  for (const n of nodes) {
    const parts = n.id.split(".");
    const rootPkg = n.package || parts[0] || "root";
    pkgCounts.set(rootPkg, (pkgCounts.get(rootPkg) || 0) + 1);
    if (parts.length >= 2) {
      if (!subpkgSets.has(rootPkg)) subpkgSets.set(rootPkg, new Set());
      subpkgSets.get(rootPkg).add(`${parts[0]}.${parts[1]}`);
    }
  }
  const splitRoots = new Set();
  for (const [rootPkg, count] of pkgCounts.entries()) {
    const subCount = subpkgSets.get(rootPkg)?.size || 0;
    if (count > 12 && subCount >= 2) {
      splitRoots.add(rootPkg);
    }
  }
  return splitRoots;
}

export function resolveNodeGroup(node, groupBy = "auto", splitRoots = new Set()) {
  const parts = node.id.split(".");
  const rootPkg = node.package || parts[0] || "root";
  const ca = node.afferent_ca || 0;
  const ce = node.efferent_ce || 0;
  const inst = Number(node.instability || 0);

  if (groupBy === "stability") {
    if (ca === 0 && ce === 0) return "4 · Isolated (Ca 0, Ce 0)";
    if (inst < 0.3) return "1 · Stable Core Hubs (I < 0.30)";
    if (inst <= 0.7) return "2 · Balanced Domain (0.30–0.70)";
    return "3 · Consumer Edge (I > 0.70)";
  }

  if (groupBy === "depth") {
    if (ce === 0) return "1 · Foundation / Sinks (Ce 0)";
    if (ce <= 3) return "2 · Core Utilities (Ce 1–3)";
    if (ce <= 7) return "3 · Mid Orchestrators (Ce 4–7)";
    return "4 · Top Consumers (Ce 8+)";
  }

  if (groupBy === "package") {
    return rootPkg;
  }

  // "auto" or "subpackage": split dense single packages into clean 2-segment containers
  if (groupBy === "subpackage" || splitRoots.has(rootPkg)) {
    if (parts.length >= 2 && !parts[1].startsWith("__")) {
      return `${parts[0]}.${parts[1]}`;
    }
    return `${rootPkg} (root)`;
  }

  return rootPkg;
}

export function computeClusteredLayout(graphData, { groupBy = "auto" } = {}) {
  const rawNodes = graphData?.nodes || [];
  const rawEdges = graphData?.edges || [];
  const rawCycles = graphData?.cycles || [];

  const cycleEdgeSet = new Set();
  for (const cycle of rawCycles) {
    if (Array.isArray(cycle) && cycle.length > 1) {
      for (let i = 0; i < cycle.length; i++) {
        const a = cycle[i];
        const b = cycle[(i + 1) % cycle.length];
        cycleEdgeSet.add(`${a}->${b}`);
      }
    }
  }

  const splitRoots = detectSubpackageSplitRoots(rawNodes);

  // Merge tiny singleton subpackages (< 2 modules) inside split root into `<root> (core)` ONLY if many singletons exist
  const provisionalCounts = new Map();
  for (const n of rawNodes) {
    const g = resolveNodeGroup(n, groupBy, splitRoots);
    provisionalCounts.set(g, (provisionalCounts.get(g) || 0) + 1);
  }

  const byGroup = new Map();
  for (const n of rawNodes) {
    let g = resolveNodeGroup(n, groupBy, splitRoots);
    if ((groupBy === "auto" || groupBy === "subpackage") && provisionalCounts.get(g) === 1) {
      const rootPkg = n.package || n.id.split(".")[0] || "root";
      if (splitRoots.has(rootPkg)) {
        g = `${rootPkg} (root)`;
      }
    }
    if (!byGroup.has(g)) byGroup.set(g, []);
    byGroup.get(g).push(n);
  }

  const groupNames = Array.from(byGroup.keys()).sort((a, b) => {
    if (groupBy === "stability" || groupBy === "depth") {
      return a.localeCompare(b);
    }
    const diff = byGroup.get(b).length - byGroup.get(a).length;
    return diff !== 0 ? diff : a.localeCompare(b);
  });

  const NODE_CELL_W = 148;
  const NODE_CELL_H = 68;
  const CLUSTER_PAD_X = 28;
  const CLUSTER_PAD_TOP = 40;
  const CLUSTER_PAD_BOTTOM = 22;

  const clusterLayouts = groupNames.map((grp) => {
    const mods = byGroup.get(grp).slice().sort((a, b) => {
      const scoreA = (a.afferent_ca || 0) + (a.efferent_ce || 0);
      const scoreB = (b.afferent_ca || 0) + (b.efferent_ce || 0);
      return scoreB - scoreA || a.id.localeCompare(b.id);
    });

    const cols = Math.min(5, Math.max(1, Math.ceil(Math.sqrt(mods.length * 1.45))));
    const rows = Math.ceil(mods.length / cols);
    const width = Math.max(210, cols * NODE_CELL_W + CLUSTER_PAD_X * 2);
    const height = Math.max(132, rows * NODE_CELL_H + CLUSTER_PAD_TOP + CLUSTER_PAD_BOTTOM);

    return { grp, mods, cols, rows, width, height };
  });

  // Pack containers cleanly into landscape rows targeting ~1.7 : 1 aspect ratio
  const totalArea = clusterLayouts.reduce((acc, c) => acc + (c.width + 56) * (c.height + 52), 0);
  const maxSingleW = clusterLayouts.reduce((mx, c) => Math.max(mx, c.width + 64), 920);
  const targetRowWidth = Math.max(maxSingleW, Math.sqrt(totalArea * 1.75));
  const CLUSTER_GAP_X = 56;
  const CLUSTER_GAP_Y = 52;

  const clusters = [];
  const positions = new Map();
  const positionedNodes = [];

  let cursorX = 36;
  let cursorY = 36;
  let rowMaxH = 0;

  for (const cl of clusterLayouts) {
    if (cursorX > 36 && cursorX + cl.width > targetRowWidth) {
      cursorX = 36;
      cursorY += rowMaxH + CLUSTER_GAP_Y;
      rowMaxH = 0;
    }

    clusters.push({
      id: cl.grp,
      label: cl.grp,
      x: cursorX,
      y: cursorY,
      width: cl.width,
      height: cl.height,
      count: cl.mods.length,
    });

    const maxConnectivity = cl.mods.reduce(
      (max, m) => Math.max(max, (m.afferent_ca || 0) + (m.efferent_ce || 0)),
      0
    );

    cl.mods.forEach((mod, idx) => {
      const col = idx % cl.cols;
      const row = Math.floor(idx / cl.cols);
      const x = cursorX + CLUSTER_PAD_X + col * NODE_CELL_W + NODE_CELL_W / 2;
      const y = cursorY + CLUSTER_PAD_TOP + row * NODE_CELL_H + NODE_CELL_H / 2 - 4;
      const connectivity = (mod.afferent_ca || 0) + (mod.efferent_ce || 0);
      const isCore = maxConnectivity > 0 && connectivity >= Math.max(3, maxConnectivity * 0.6);

      const nodeObj = {
        ...mod,
        group: cl.grp,
        x,
        y,
        isCore,
        connectivity,
        radius: isCore ? 13 : 8 + Math.min(4, Math.floor(connectivity / 4)),
      };
      positions.set(mod.id, nodeObj);
      positionedNodes.push(nodeObj);
    });

    cursorX += cl.width + CLUSTER_GAP_X;
    rowMaxH = Math.max(rowMaxH, cl.height);
  }

  let maxX = 900;
  let maxY = 560;
  if (clusters.length > 0) {
    maxX = Math.max(...clusters.map((c) => c.x + c.width)) + 36;
    maxY = Math.max(...clusters.map((c) => c.y + c.height)) + 36;
  }

  const edges = rawEdges
    .map((e) => {
      const src = positions.get(e.source);
      const tgt = positions.get(e.target);
      if (!src || !tgt) return null;
      return {
        ...e,
        x1: src.x,
        y1: src.y,
        x2: tgt.x,
        y2: tgt.y,
        isIntraGroup: src.group === tgt.group,
        isCycle: cycleEdgeSet.has(`${e.source}->${e.target}`),
      };
    })
    .filter(Boolean);

  return {
    clusters,
    nodes: positionedNodes,
    edges,
    bounds: { width: maxX, height: maxY },
  };
}
