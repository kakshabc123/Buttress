/**
 * Graph Layout Engine
 * Organizes nodes into package clusters and computes 2D coordinates.
 */
export function computeGraphLayout(nodes, edges) {
  // Group nodes by package prefix
  const clusters = new Map();
  for (const node of nodes) {
    const pkg = node.package || "root";
    if (!clusters.has(pkg)) {
      clusters.set(pkg, []);
    }
    clusters.get(pkg).push(node);
  }

  const clusterLayouts = [];
  let clusterX = 40;
  const nodeWidth = 240;
  const nodeHeight = 38;
  const nodeGapY = 16;
  const nodePadding = 20;

  for (const [pkg, pkgNodes] of clusters.entries()) {
    const headerHeight = 36;
    const innerHeight = pkgNodes.length * (nodeHeight + nodeGapY);
    const clusterHeight = headerHeight + innerHeight + nodePadding;
    const clusterWidth = nodeWidth + nodePadding * 2;

    const positionedNodes = pkgNodes.map((n, idx) => {
      const nx = clusterX + nodePadding;
      const ny = 40 + headerHeight + idx * (nodeHeight + nodeGapY);
      return {
        ...n,
        x: nx,
        y: ny,
        width: nodeWidth,
        height: nodeHeight,
        cx: nx + nodeWidth / 2,
        cy: ny + nodeHeight / 2,
      };
    });

    clusterLayouts.push({
      pkg,
      x: clusterX,
      y: 40,
      width: clusterWidth,
      height: clusterHeight,
      nodes: positionedNodes,
    });

    clusterX += clusterWidth + 80;
  }

  // Create node lookup map for edge calculation
  const nodeMap = new Map();
  for (const cl of clusterLayouts) {
    for (const n of cl.nodes) {
      nodeMap.set(n.id, n);
    }
  }

  const positionedEdges = edges.map((edge) => {
    const src = nodeMap.get(edge.source);
    const tgt = nodeMap.get(edge.target);
    return {
      ...edge,
      srcNode: src,
      tgtNode: tgt,
    };
  }).filter((e) => e.srcNode && e.tgtNode);

  return {
    clusters: clusterLayouts,
    nodes: Array.from(nodeMap.values()),
    edges: positionedEdges,
  };
}

