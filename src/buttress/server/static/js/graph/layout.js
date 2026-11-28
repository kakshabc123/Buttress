/**
 * 2D Clustered Architecture Graph Layout Engine.
 * Organizes modules cleanly inside balanced package containers with core hubs prominent.
 */

export function computeClusteredLayout(graphData) {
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

  // Group nodes by top-level package
  const byPackage = new Map();
  for (const n of rawNodes) {
    const pkg = n.package || n.id.split(".")[0] || "root";
    if (!byPackage.has(pkg)) byPackage.set(pkg, []);
    byPackage.get(pkg).push(n);
  }

  const pkgNames = Array.from(byPackage.keys()).sort((a, b) => {
    const diff = byPackage.get(b).length - byPackage.get(a).length;
    return diff !== 0 ? diff : a.localeCompare(b);
  });

  // Compute balanced cluster bounding boxes & inner 2D grid/hub coordinates
  const NODE_CELL_W = 132;
  const NODE_CELL_H = 62;
  const CLUSTER_PAD_X = 32;
  const CLUSTER_PAD_TOP = 38;
  const CLUSTER_PAD_BOTTOM = 24;

  const clusterLayouts = pkgNames.map((pkg) => {
    const mods = byPackage.get(pkg).slice().sort((a, b) => {
      const scoreA = (a.afferent_ca || 0) + (a.efferent_ce || 0);
      const scoreB = (b.afferent_ca || 0) + (b.efferent_ce || 0);
      return scoreB - scoreA || a.id.localeCompare(b.id);
    });

    const cols = Math.min(4, Math.max(1, Math.ceil(Math.sqrt(mods.length * 1.4))));
    const rows = Math.ceil(mods.length / cols);
    const width = Math.max(190, cols * NODE_CELL_W + CLUSTER_PAD_X * 2);
    const height = Math.max(130, rows * NODE_CELL_H + CLUSTER_PAD_TOP + CLUSTER_PAD_BOTTOM);

    return { pkg, mods, cols, rows, width, height };
  });

  // Arrange clusters across rows keeping overall canvas close to 16:10
  const totalArea = clusterLayouts.reduce((acc, c) => acc + c.width * c.height, 0);
  const targetRowWidth = Math.max(760, Math.sqrt(totalArea * 1.55));
  const CLUSTER_GAP_X = 48;
  const CLUSTER_GAP_Y = 44;

  const clusters = [];
  const positions = new Map();
  const positionedNodes = [];

  let cursorX = 32;
  let cursorY = 32;
  let rowMaxH = 0;

  for (const cl of clusterLayouts) {
    if (cursorX > 32 && cursorX + cl.width > targetRowWidth) {
      cursorX = 32;
      cursorY += rowMaxH + CLUSTER_GAP_Y;
      rowMaxH = 0;
    }

    clusters.push({
      id: cl.pkg,
      label: cl.pkg,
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
      const isCore = maxConnectivity > 0 && connectivity >= Math.max(2, maxConnectivity * 0.65);

      const nodeObj = {
        ...mod,
        x,
        y,
        isCore,
        connectivity,
        radius: isCore ? 14 : 9 + Math.min(4, Math.floor(connectivity / 3)),
      };
      positions.set(mod.id, nodeObj);
      positionedNodes.push(nodeObj);
    });

    cursorX += cl.width + CLUSTER_GAP_X;
    rowMaxH = Math.max(rowMaxH, cl.height);
  }

  let maxX = 800;
  let maxY = 500;
  if (clusters.length > 0) {
    maxX = Math.max(...clusters.map((c) => c.x + c.width)) + 32;
    maxY = Math.max(...clusters.map((c) => c.y + c.height)) + 32;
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
