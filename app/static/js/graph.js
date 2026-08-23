/**
 * TechGraph Visualization Engine
 * Powered by Vis-Network for interactive graph exploration.
 */

const LABEL_COLORS = {
  Technology: { background: '#0891b2', border: '#06b6d4', highlight: { background: '#06b6d4', border: '#38bdf8' } },
  Language: { background: '#0891b2', border: '#06b6d4', highlight: { background: '#06b6d4', border: '#38bdf8' } },
  Framework: { background: '#0284c7', border: '#38bdf8', highlight: { background: '#38bdf8', border: '#7dd3fc' } },
  Library: { background: '#0284c7', border: '#38bdf8', highlight: { background: '#38bdf8', border: '#7dd3fc' } },
  Database: { background: '#0d9488', border: '#14b8a6', highlight: { background: '#14b8a6', border: '#5eead4' } },
  Project: { background: '#4f46e5', border: '#6366f1', highlight: { background: '#6366f1', border: '#818cf8' } },
  Domain: { background: '#059669', border: '#10b981', highlight: { background: '#10b981', border: '#34d399' } },
  Skill: { background: '#d97706', border: '#f59e0b', highlight: { background: '#f59e0b', border: '#fbbf24' } },
  Role: { background: '#e11d48', border: '#f43f5e', highlight: { background: '#f43f5e', border: '#fb7185' } },
  Company: { background: '#9333ea', border: '#a855f7', highlight: { background: '#a855f7', border: '#c084fc' } },
  Default: { background: '#475569', border: '#64748b', highlight: { background: '#64748b', border: '#94a3b8' } },
};

class GraphVisualizer {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    this.network = null;
    this.nodesDataSet = new vis.DataSet([]);
    this.edgesDataSet = new vis.DataSet([]);
    this.allNodes = [];
    this.allEdges = [];
    this.activeFilter = 'All';
    this.physicsEnabled = true;
    this.onNodeSelected = null;
    this.init();
  }

  init() {
    if (!this.container) return;

    const data = {
      nodes: this.nodesDataSet,
      edges: this.edgesDataSet,
    };

    const options = {
      nodes: {
        shape: 'dot',
        size: 18,
        font: {
          color: '#f8fafc',
          size: 12,
          face: 'Inter, sans-serif',
          strokeWidth: 2,
          strokeColor: '#0b0f19',
        },
        borderWidth: 2,
        shadow: {
          enabled: true,
          color: 'rgba(0,0,0,0.5)',
          size: 6,
          x: 0,
          y: 2,
        },
      },
      edges: {
        arrows: {
          to: { enabled: true, scaleFactor: 0.6 },
        },
        color: {
          color: '#334155',
          highlight: '#38bdf8',
          hover: '#64748b',
        },
        font: {
          color: '#94a3b8',
          size: 10,
          face: 'JetBrains Mono, monospace',
          strokeWidth: 2,
          strokeColor: '#0b0f19',
          align: 'middle',
        },
        smooth: {
          type: 'continuous',
          roundness: 0.2,
        },
        width: 1.5,
      },
      physics: {
        enabled: true,
        solver: 'barnesHut',
        barnesHut: {
          gravitationalConstant: -3500,
          centralGravity: 0.3,
          springLength: 95,
          springConstant: 0.04,
          damping: 0.09,
          avoidOverlap: 0.2,
        },
        stabilization: {
          enabled: true,
          iterations: 150,
          updateInterval: 25,
        },
      },
      interaction: {
        hover: true,
        tooltipDelay: 150,
        hideEdgesOnDrag: true,
        zoomView: true,
        dragView: true,
      },
    };

    this.network = new vis.Network(this.container, data, options);

    // Event Listeners
    this.network.on('click', (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        const node = this.allNodes.find((n) => n.id === nodeId);
        if (node && this.onNodeSelected) {
          this.onNodeSelected(node);
        }
      }
    });

    this.network.on('doubleClick', (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        this.expandNode(nodeId);
      }
    });
  }

  setData(nodes, edges, centerId = null) {
    this.allNodes = nodes;
    this.allEdges = edges;
    this.renderFiltered();

    if (centerId) {
      setTimeout(() => {
        this.focusNode(centerId);
      }, 300);
    }
  }

  renderFiltered() {
    let filteredNodes = this.allNodes;
    if (this.activeFilter && this.activeFilter !== 'All') {
      filteredNodes = this.allNodes.filter(
        (n) => n.label === this.activeFilter || (n.labels && n.labels.includes(this.activeFilter))
      );
    }

    const nodeIds = new Set(filteredNodes.map((n) => n.id));

    const visNodes = filteredNodes.map((node) => {
      const colors = LABEL_COLORS[node.label] || LABEL_COLORS.Default;
      let size = 16;
      if (node.label === 'Technology') size = 20;
      if (node.label === 'Project') size = 22;
      if (node.label === 'Domain') size = 24;

      return {
        id: node.id,
        label: node.name,
        title: `<b>${node.name}</b> (${node.label})<br/>${node.category || ''}<br/>${node.description || ''}`,
        color: colors,
        size: size,
        font: { size: size > 20 ? 13 : 11 },
      };
    });

    const visEdges = this.allEdges
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map((e) => ({
        id: e.id,
        from: e.source,
        to: e.target,
        label: e.type,
      }));

    this.nodesDataSet.clear();
    this.edgesDataSet.clear();
    this.nodesDataSet.add(visNodes);
    this.edgesDataSet.add(visEdges);
  }

  setFilter(filterLabel) {
    this.activeFilter = filterLabel;
    this.renderFiltered();
  }

  togglePhysics() {
    this.physicsEnabled = !this.physicsEnabled;
    this.network.setOptions({ physics: { enabled: this.physicsEnabled } });
    return this.physicsEnabled;
  }

  focusNode(nodeId) {
    if (!this.network) return;
    this.network.focus(nodeId, {
      scale: 1.3,
      animation: {
        duration: 600,
        easingFunction: 'easeInOutQuad',
      },
    });
    this.network.selectNodes([nodeId]);
  }

  fit() {
    if (this.network) {
      this.network.fit({ animation: { duration: 500, easingFunction: 'easeInOutQuad' } });
    }
  }

  zoomIn() {
    if (!this.network) return;
    const scale = this.network.getScale() * 1.25;
    this.network.moveTo({ scale, animation: { duration: 200 } });
  }

  zoomOut() {
    if (!this.network) return;
    const scale = this.network.getScale() * 0.8;
    this.network.moveTo({ scale, animation: { duration: 200 } });
  }

  async expandNode(nodeId) {
    try {
      const subgraph = await window.API.getEntity(nodeId);
      if (subgraph && subgraph.nodes) {
        // Merge new nodes
        const existingNodeIds = new Set(this.allNodes.map((n) => n.id));
        const newNodes = subgraph.nodes.filter((n) => !existingNodeIds.has(n.id));
        this.allNodes.push(...newNodes);

        // Merge new edges
        const existingEdgeIds = new Set(this.allEdges.map((e) => e.id));
        const newEdges = subgraph.edges.filter((e) => !existingEdgeIds.has(e.id));
        this.allEdges.push(...newEdges);

        this.renderFiltered();
        this.focusNode(nodeId);
      }
    } catch (e) {
      console.warn('Failed to expand node:', e);
    }
  }
}

window.GraphVisualizer = GraphVisualizer;
