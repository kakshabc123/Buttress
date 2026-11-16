/**
 * SVG Graph Renderer
 */
export function renderGraphToSvg(rootGroup, layout, onSelectNode, selectedNodeId = null) {
  rootGroup.innerHTML = "";

  // 1. Render Package Clusters
  for (const cluster of layout.clusters) {
    const gCluster = document.createElementNS("http://www.w3.org/2000/svg", "g");
    gCluster.setAttribute("class", "cluster-group");

    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("class", "cluster-boundary");
    rect.setAttribute("x", cluster.x);
    rect.setAttribute("y", cluster.y);
    rect.setAttribute("width", cluster.width);
    rect.setAttribute("height", cluster.height);
    gCluster.appendChild(rect);

    const title = document.createElementNS("http://www.w3.org/2000/svg", "text");
    title.setAttribute("class", "cluster-title");
    title.setAttribute("x", cluster.x + 16);
    title.setAttribute("y", cluster.y + 24);
    title.textContent = `PACKAGE: ${cluster.pkg}`;
    gCluster.appendChild(title);

    rootGroup.appendChild(gCluster);
  }

  // 2. Render Edges
  for (const edge of layout.edges) {
    const isSelected = selectedNodeId && (edge.source === selectedNodeId || edge.target === selectedNodeId);
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    
    // Connect edge from right of source to left of target (or bottom to top)
    const x1 = edge.srcNode.x + edge.srcNode.width;
    const y1 = edge.srcNode.cy;
    const x2 = edge.tgtNode.x;
    const y2 = edge.tgtNode.cy;

    // Smooth cubic bezier curve
    const dx = Math.abs(x2 - x1) * 0.5;
    const d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;

    let edgeClass = "edge-line";
    if (isSelected) edgeClass += " highlight";
    if (edge.in_cycle) edgeClass += " cycle";
    if (edge.is_violation) edgeClass += " violation";

    path.setAttribute("class", edgeClass);
    path.setAttribute("d", d);
    path.setAttribute("marker-end", isSelected ? "url(#arrow-selected)" : "url(#arrow)");
    rootGroup.appendChild(path);
  }

  // 3. Render Nodes
  for (const node of layout.nodes) {
    const gNode = document.createElementNS("http://www.w3.org/2000/svg", "g");
    const isSelected = node.id === selectedNodeId;
    let nodeClass = "node-group";
    if (isSelected) nodeClass += " selected";
    if (node.in_cycle) nodeClass += " in-cycle";

    gNode.setAttribute("class", nodeClass);
    gNode.setAttribute("data-node-id", node.id);

    const box = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    box.setAttribute("class", "node-box");
    box.setAttribute("x", node.x);
    box.setAttribute("y", node.y);
    box.setAttribute("width", node.width);
    box.setAttribute("height", node.height);
    gNode.appendChild(box);

    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("class", "node-label");
    text.setAttribute("x", node.x + 12);
    text.setAttribute("y", node.y + 24);
    text.textContent = node.id;
    gNode.appendChild(text);

    gNode.addEventListener("click", () => {
      onSelectNode(node.id);
    });

    rootGroup.appendChild(gNode);
  }
}

