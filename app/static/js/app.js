/**
 * TechGraph Main Application Controller
 * Handles tabs, search, user interactions, and state synchronization.
 */

document.addEventListener('DOMContentLoaded', () => {
  const App = {
    graph: null,
    currentEntity: null,
    allTechNames: [],
    allDomainNames: [],
    showcaseQueries: [],
    activeQueryId: 'search',

    async init() {
      console.log('Initializing TechGraph Web Application...');
      this.initTabs();
      this.initSearch();
      this.initGraphVisualizer();
      this.initPathFinder();
      this.initRecommendations();
      this.initBlastRadius();
      this.initDomainBridges();
      this.initCypherLab();

      // Check health & load stats
      await this.checkHealth();
      await this.loadInitialData();

      // Start periodic health heartbeat (every 30s)
      setInterval(() => this.checkHealth(), 30000);
    },

    // ------------------------------------------------------------------------
    // Health & Status Heartbeat
    // ------------------------------------------------------------------------
    async checkHealth() {
      const statusPill = document.getElementById('db-status-pill');
      const statusText = document.getElementById('db-status-text');

      try {
        const health = await window.API.getHealth();
        if (health.status === 'healthy') {
          statusPill.className = 'status-pill healthy';
          statusText.textContent = 'CognoDB Connected';
        } else {
          statusPill.className = 'status-pill degraded';
          statusText.textContent = 'Degraded Mode';
        }
      } catch (err) {
        statusPill.className = 'status-pill error';
        statusText.textContent = 'CognoDB Offline';
      }
    },

    // ------------------------------------------------------------------------
    // Tabs Navigation
    // ------------------------------------------------------------------------
    initTabs() {
      const tabBtns = document.querySelectorAll('.tab-btn');
      tabBtns.forEach((btn) => {
        btn.addEventListener('click', () => {
          const tabId = btn.getAttribute('data-tab');
          this.switchTab(tabId);
        });
      });
    },

    switchTab(tabId) {
      document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));

      const activeBtn = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
      const activePane = document.getElementById(tabId);

      if (activeBtn) activeBtn.classList.add('active');
      if (activePane) activePane.classList.add('active');

      if (tabId === 'tab-explorer' && this.graph) {
        setTimeout(() => this.graph.fit(), 200);
      }
    },

    // ------------------------------------------------------------------------
    // Initial Data & Statistics
    // ------------------------------------------------------------------------
    async loadInitialData() {
      try {
        const stats = await window.API.getStats();
        this.renderStats(stats);

        // Load explorer graph
        const graphData = await window.API.getExplorationGraph('', '', 120);
        if (graphData && graphData.nodes) {
          this.graph.setData(graphData.nodes, graphData.edges);
          this.populateDropdowns(graphData.nodes);
        }

        // Load ecosystems
        const ecosystems = await window.API.getEcosystems(8);
        this.renderEcosystems(ecosystems);
      } catch (err) {
        console.warn('Initial data load in degraded mode:', err);
      }
    },

    renderStats(stats) {
      document.getElementById('stat-total-nodes').textContent = stats.total_nodes || 0;
      document.getElementById('stat-total-rels').textContent = stats.total_relationships || 0;
      document.getElementById('stat-total-techs').textContent =
        (stats.node_counts && stats.node_counts.Technology) || 0;
      document.getElementById('stat-total-projs').textContent =
        (stats.node_counts && stats.node_counts.Project) || 0;

      // Render top hubs
      const hubsList = document.getElementById('top-hubs-list');
      if (hubsList && stats.top_hubs) {
        hubsList.innerHTML = stats.top_hubs
          .slice(0, 6)
          .map(
            (hub) => `
            <div class="search-result-item" onclick="window.App.inspectEntity('${hub.name}')">
              <div class="result-info">
                <span class="result-name">${hub.name}</span>
                <span class="result-desc">${hub.category || hub.label}</span>
              </div>
              <span class="badge ${hub.label}">${hub.connections_count} links</span>
            </div>
          `
          )
          .join('');
      }
    },

    renderEcosystems(ecoData) {
      const container = document.getElementById('ecosystems-list');
      if (!container || !ecoData.clusters) return;

      container.innerHTML = ecoData.clusters
        .map(
          (c) => `
          <div class="card" style="margin-bottom: 12px; padding: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
              <span style="font-weight: 600; color: #f8fafc;">${c.project_a} ↔ ${c.project_b}</span>
              <span class="rec-score-badge">${Math.round(c.jaccard_similarity * 100)}% Stack Overlap</span>
            </div>
            <div style="font-size: 12px; color: #94a3b8; margin-bottom: 6px;">
              Shared (${c.overlap_count}): ${c.shared_technologies.join(', ')}
            </div>
          </div>
        `
        )
        .join('');
    },

    populateDropdowns(nodes) {
      this.allTechNames = nodes
        .filter((n) => n.label === 'Technology' || n.label === 'Language' || n.label === 'Framework')
        .map((n) => n.name)
        .sort();

      this.allDomainNames = nodes
        .filter((n) => n.label === 'Domain')
        .map((n) => n.name)
        .sort();

      const fillSelect = (selectId, items, defaultVal) => {
        const sel = document.getElementById(selectId);
        if (!sel) return;
        sel.innerHTML = items.map((item) => `<option value="${item}" ${item === defaultVal ? 'selected' : ''}>${item}</option>`).join('');
      };

      fillSelect('path-source-select', this.allTechNames, 'PyTorch');
      fillSelect('path-target-select', this.allTechNames, 'FastAPI');
      fillSelect('rec-tech-select', this.allTechNames, 'FastAPI');
      fillSelect('impact-tech-select', this.allTechNames, 'Kafka');
      fillSelect('bridge-domain-a-select', this.allDomainNames, 'Artificial Intelligence');
      fillSelect('bridge-domain-b-select', this.allDomainNames, 'Cloud & DevOps');
    },

    // ------------------------------------------------------------------------
    // Search Autocomplete
    // ------------------------------------------------------------------------
    initSearch() {
      const searchInput = document.getElementById('global-search-input');
      const searchDropdown = document.getElementById('search-dropdown');
      let debounceTimer;

      searchInput.addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        const query = e.target.value.trim();

        if (query.length < 1) {
          searchDropdown.classList.remove('active');
          return;
        }

        debounceTimer = setTimeout(async () => {
          try {
            const resp = await window.API.search(query, '', 8);
            if (resp.results && resp.results.length > 0) {
              searchDropdown.innerHTML = resp.results
                .map(
                  (item) => `
                  <div class="search-result-item" onclick="window.App.inspectEntity('${item.name}')">
                    <div class="result-info">
                      <span class="result-name">${item.name}</span>
                      <span class="result-desc">${item.description || item.category || ''}</span>
                    </div>
                    <span class="badge ${item.label}">${item.label}</span>
                  </div>
                `
                )
                .join('');
              searchDropdown.classList.add('active');
            } else {
              searchDropdown.innerHTML = `
                <div style="padding: 14px; text-align: center; color: #64748b; font-size: 13px;">
                  No entities found matching "${query}"
                </div>
              `;
              searchDropdown.classList.add('active');
            }
          } catch (err) {
            console.error('Search error:', err);
          }
        }, 250);
      });

      document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !searchDropdown.contains(e.target)) {
          searchDropdown.classList.remove('active');
        }
      });
    },

    // ------------------------------------------------------------------------
    // Graph Explorer Canvas
    // ------------------------------------------------------------------------
    initGraphVisualizer() {
      this.graph = new GraphVisualizer('network-canvas');

      this.graph.onNodeSelected = (node) => {
        this.renderNodeDrawer(node);
      };

      // Filter chips
      const chips = document.querySelectorAll('.filter-chip');
      chips.forEach((chip) => {
        chip.addEventListener('click', () => {
          chips.forEach((c) => c.classList.remove('active'));
          chip.classList.add('active');
          const filter = chip.getAttribute('data-filter');
          this.graph.setFilter(filter);
        });
      });

      // Controls
      document.getElementById('btn-zoom-in')?.addEventListener('click', () => this.graph.zoomIn());
      document.getElementById('btn-zoom-out')?.addEventListener('click', () => this.graph.zoomOut());
      document.getElementById('btn-fit-graph')?.addEventListener('click', () => this.graph.fit());
      document.getElementById('btn-toggle-physics')?.addEventListener('click', (e) => {
        const active = this.graph.togglePhysics();
        e.currentTarget.style.color = active ? '#38bdf8' : '#64748b';
      });
    },

    renderNodeDrawer(node) {
      const drawer = document.getElementById('node-drawer-content');
      if (!drawer) return;

      this.currentEntity = node;

      drawer.innerHTML = `
        <div class="drawer-node-header">
          <div>
            <h3 class="node-title">${node.name}</h3>
            <span class="badge ${node.label}" style="margin-top: 4px;">${node.label}</span>
          </div>
        </div>
        <p class="node-desc">${node.description || 'No description available.'}</p>
        
        <div class="node-meta-group">
          <div class="meta-heading">Category</div>
          <div style="color: #94a3b8; font-size: 13px;">${node.category || 'General'}</div>
        </div>

        <div class="node-meta-group">
          <div class="meta-heading">Graph Actions</div>
          <div class="drawer-actions">
            <button class="btn btn-primary" onclick="window.App.expandEgoNetwork('${node.name}')">
              <i data-lucide="maximize-2"></i> Expand Ego Network
            </button>
            <button class="btn btn-secondary" onclick="window.App.startPathFrom('${node.name}')">
              <i data-lucide="git-merge"></i> Find Path From Here
            </button>
            <button class="btn btn-secondary" onclick="window.App.getRecommendationsFor('${node.name}')">
              <i data-lucide="sparkles"></i> Recommendations
            </button>
            <button class="btn btn-secondary" onclick="window.App.analyzeImpactFor('${node.name}')">
              <i data-lucide="alert-triangle"></i> Blast Radius
            </button>
          </div>
        </div>
      `;

      if (window.lucide) window.lucide.createIcons();
    },

    async inspectEntity(name) {
      document.getElementById('search-dropdown')?.classList.remove('active');
      this.switchTab('tab-explorer');

      try {
        const egoGraph = await window.API.getEntity(name);
        if (egoGraph && egoGraph.nodes) {
          this.graph.setData(egoGraph.nodes, egoGraph.edges, egoGraph.center_id);
          const centerNode = egoGraph.nodes.find((n) => n.name === name || n.id === egoGraph.center_id);
          if (centerNode) this.renderNodeDrawer(centerNode);
        }
      } catch (err) {
        console.error('Failed to inspect entity:', err);
      }
    },

    async expandEgoNetwork(name) {
      await this.inspectEntity(name);
    },

    // ------------------------------------------------------------------------
    // Path Finder
    // ------------------------------------------------------------------------
    initPathFinder() {
      const form = document.getElementById('path-finder-form');
      const swapBtn = document.getElementById('btn-swap-path');

      swapBtn?.addEventListener('click', () => {
        const src = document.getElementById('path-source-select');
        const tgt = document.getElementById('path-target-select');
        const temp = src.value;
        src.value = tgt.value;
        tgt.value = temp;
      });

      form?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const source = document.getElementById('path-source-select').value;
        const target = document.getElementById('path-target-select').value;
        await this.runPathFinder(source, target);
      });
    },

    async runPathFinder(source, target) {
      const resultContainer = document.getElementById('path-results-container');
      resultContainer.innerHTML = `
        <div class="loading-state">
          <div class="spinner"></div>
          <div>Discovering shortest graph path through CognoDB...</div>
        </div>
      `;

      try {
        const pathData = await window.API.findPath(source, target);
        if (pathData.paths && pathData.paths.length > 0) {
          const path = pathData.paths[0];
          let traceHtml = '';

          path.nodes.forEach((node, idx) => {
            traceHtml += `
              <div class="path-node-step">
                <span class="badge ${node.label}">${node.label}</span>
                <span class="step-name">${node.name}</span>
              </div>
            `;

            if (idx < path.edges.length) {
              const edge = path.edges[idx];
              traceHtml += `
                <div class="path-edge-arrow">
                  <span>—[${edge.type}]→</span>
                </div>
              `;
            }
          });

          resultContainer.innerHTML = `
            <div class="path-result-card">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <h4 style="font-weight: 600; font-size: 15px; color: #f8fafc;">
                  Path Found: ${path.length} Hop${path.length > 1 ? 's' : ''}
                </h4>
                <span class="rec-score-badge">Multi-Hop Traversal</span>
              </div>
              <div class="path-trace-container">
                ${traceHtml}
              </div>
              <div class="path-explanation-text">
                <strong>Graph Explanation:</strong> ${path.explanation}
              </div>
            </div>
          `;
        } else {
          resultContainer.innerHTML = `
            <div class="empty-state">
              <i data-lucide="slash" style="font-size: 28px; color: #64748b;"></i>
              <div>No connecting path found between <strong>${source}</strong> and <strong>${target}</strong> within 6 hops.</div>
            </div>
          `;
          if (window.lucide) window.lucide.createIcons();
        }
      } catch (err) {
        resultContainer.innerHTML = `
          <div class="error-banner">
            <i data-lucide="alert-circle"></i>
            <div>${err.message || 'Failed to compute graph path.'}</div>
          </div>
        `;
        if (window.lucide) window.lucide.createIcons();
      }
    },

    startPathFrom(name) {
      this.switchTab('tab-pathfinder');
      const src = document.getElementById('path-source-select');
      if (src) src.value = name;
    },

    // ------------------------------------------------------------------------
    // Recommendations
    // ------------------------------------------------------------------------
    initRecommendations() {
      const sel = document.getElementById('rec-tech-select');
      sel?.addEventListener('change', () => this.runRecommendations(sel.value));

      document.getElementById('btn-get-recs')?.addEventListener('click', () => {
        if (sel) this.runRecommendations(sel.value);
      });
    },

    async runRecommendations(techName) {
      const container = document.getElementById('recs-container');
      container.innerHTML = `
        <div class="loading-state">
          <div class="spinner"></div>
          <div>Computing graph-native recommendations for ${techName}...</div>
        </div>
      `;

      try {
        const resp = await window.API.getRecommendations(techName, 8);
        if (resp.recommendations && resp.recommendations.length > 0) {
          container.innerHTML = resp.recommendations
            .map(
              (rec) => `
              <div class="rec-card">
                <div>
                  <div class="rec-header">
                    <div>
                      <h4 style="font-weight: 700; font-size: 15px; color: #f8fafc;">${rec.name}</h4>
                      <span class="badge ${rec.label}">${rec.category || rec.label}</span>
                    </div>
                    <span class="rec-score-badge">Affinity Score: ${rec.score}</span>
                  </div>
                  <p style="font-size: 12px; color: #94a3b8; margin-top: 6px;">${rec.description || ''}</p>
                  <ul class="rec-reasons-list">
                    ${rec.reasons.map((r) => `<li>• ${r}</li>`).join('')}
                  </ul>
                </div>
                <div class="rec-trail">
                  Reasoning: ${rec.path_trail.join(' ➔ ')}
                </div>
              </div>
            `
            )
            .join('');
        } else {
          container.innerHTML = `
            <div class="empty-state">
              <div>No graph recommendations found for ${techName}.</div>
            </div>
          `;
        }
      } catch (err) {
        container.innerHTML = `
          <div class="error-banner">
            <div>${err.message || 'Failed to generate recommendations.'}</div>
          </div>
        `;
      }
    },

    getRecommendationsFor(name) {
      this.switchTab('tab-recommendations');
      const sel = document.getElementById('rec-tech-select');
      if (sel) {
        sel.value = name;
        this.runRecommendations(name);
      }
    },

    // ------------------------------------------------------------------------
    // Blast Radius & Impact
    // ------------------------------------------------------------------------
    initBlastRadius() {
      const sel = document.getElementById('impact-tech-select');
      sel?.addEventListener('change', () => this.runBlastRadius(sel.value));

      document.getElementById('btn-run-impact')?.addEventListener('click', () => {
        if (sel) this.runBlastRadius(sel.value);
      });
    },

    async runBlastRadius(techName) {
      const container = document.getElementById('impact-container');
      container.innerHTML = `
        <div class="loading-state">
          <div class="spinner"></div>
          <div>Tracing downstream blast radius for ${techName}...</div>
        </div>
      `;

      try {
        const impact = await window.API.getImpact(techName);
        container.innerHTML = `
          <div class="impact-summary-banner">
            <strong>Architectural Impact Assessment:</strong><br/>
            ${impact.summary}
          </div>
          <table class="impact-table">
            <thead>
              <tr>
                <th>Entity</th>
                <th>Type</th>
                <th>Relationship</th>
                <th>Severity</th>
                <th>Impact Context</th>
              </tr>
            </thead>
            <tbody>
              ${impact.impacts
                .map(
                  (item) => `
                <tr>
                  <td style="font-weight: 600; color: #f8fafc;">${item.name}</td>
                  <td><span class="badge ${item.label}">${item.label}</span></td>
                  <td style="font-family: monospace; color: #38bdf8;">${item.relationship}</td>
                  <td><span class="severity-pill ${item.severity}">${item.severity}</span></td>
                  <td style="color: #94a3b8; font-size: 12px;">${item.context || 'Direct dependency'}</td>
                </tr>
              `
                )
                .join('')}
            </tbody>
          </table>
        `;
      } catch (err) {
        container.innerHTML = `
          <div class="error-banner">
            <div>${err.message || 'Failed to analyze impact.'}</div>
          </div>
        `;
      }
    },

    analyzeImpactFor(name) {
      this.switchTab('tab-impact');
      const sel = document.getElementById('impact-tech-select');
      if (sel) {
        sel.value = name;
        this.runBlastRadius(name);
      }
    },

    // ------------------------------------------------------------------------
    // Domain Bridges
    // ------------------------------------------------------------------------
    initDomainBridges() {
      const form = document.getElementById('bridge-form');
      form?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const domA = document.getElementById('bridge-domain-a-select').value;
        const domB = document.getElementById('bridge-domain-b-select').value;
        await this.runDomainBridges(domA, domB);
      });
    },

    async runDomainBridges(domainA, domainB) {
      const container = document.getElementById('bridge-results-container');
      container.innerHTML = `
        <div class="loading-state">
          <div class="spinner"></div>
          <div>Identifying cross-domain bridges between ${domainA} and ${domainB}...</div>
        </div>
      `;

      try {
        const data = await window.API.getDomainBridges(domainA, domainB, 10);
        if (data.bridges && data.bridges.length > 0) {
          container.innerHTML = `
            <div class="recs-grid">
              ${data.bridges
                .map(
                  (b) => `
                <div class="rec-card">
                  <div class="rec-header">
                    <div>
                      <h4 style="font-weight: 700; font-size: 15px; color: #f8fafc;">${b.name}</h4>
                      <span class="badge Technology">${b.category || 'Bridge Technology'}</span>
                    </div>
                    <span class="rec-score-badge">Bridge Score: ${b.bridge_score}</span>
                  </div>
                  <p style="font-size: 12px; color: #94a3b8; margin: 8px 0;">${b.description || ''}</p>
                  <div style="font-size: 12px; color: #38bdf8;">
                    Connecting Projects: ${b.connecting_projects.join(', ')}
                  </div>
                </div>
              `
                )
                .join('')}
            </div>
          `;
        } else {
          container.innerHTML = `
            <div class="empty-state">
              <div>No direct bridge technologies found between "${domainA}" and "${domainB}".</div>
            </div>
          `;
        }
      } catch (err) {
        container.innerHTML = `
          <div class="error-banner">
            <div>${err.message || 'Failed to compute domain bridges.'}</div>
          </div>
        `;
      }
    },

    // ------------------------------------------------------------------------
    // Cypher Query Showcase & Lab
    // ------------------------------------------------------------------------
    async initCypherLab() {
      try {
        this.showcaseQueries = await window.API.getCypherShowcase();
        const listContainer = document.getElementById('cypher-query-list');
        if (!listContainer) return;

        listContainer.innerHTML = this.showcaseQueries
          .map(
            (q, idx) => `
            <button class="query-item-btn ${idx === 0 ? 'active' : ''}" data-qid="${q.id}" onclick="window.App.selectCypherQuery('${q.id}')">
              <span>${q.title}</span>
              <span class="badge" style="font-size: 9px;">${q.multihop_depth || 'Cypher'}</span>
            </button>
          `
          )
          .join('');

        if (this.showcaseQueries.length > 0) {
          this.selectCypherQuery(this.showcaseQueries[0].id);
        }

        document.getElementById('btn-run-cypher')?.addEventListener('click', () => {
          this.executeActiveCypherQuery();
        });
      } catch (err) {
        console.warn('Cypher showcase load error:', err);
      }
    },

    selectCypherQuery(queryId) {
      this.activeQueryId = queryId;
      document.querySelectorAll('.query-item-btn').forEach((btn) => {
        btn.classList.toggle('active', btn.getAttribute('data-qid') === queryId);
      });

      const q = this.showcaseQueries.find((item) => item.id === queryId);
      if (!q) return;

      document.getElementById('cypher-title').textContent = q.title;
      document.getElementById('cypher-explanation').textContent = q.explanation;
      document.getElementById('cypher-code-block').textContent = q.cypher;
      document.getElementById('cypher-relational-comparison').textContent = q.why_relational_awkward;
      document.getElementById('cypher-output-viewer').textContent = '// Click "Run Query on CognoDB" to execute...';
      document.getElementById('cypher-exec-time').textContent = '0.0ms';
    },

    async executeActiveCypherQuery() {
      const outputViewer = document.getElementById('cypher-output-viewer');
      const timeBadge = document.getElementById('cypher-exec-time');

      outputViewer.textContent = '// Executing parameterized Cypher against CognoDB instance...';

      try {
        const resp = await window.API.executeCypher(this.activeQueryId);
        timeBadge.textContent = `${resp.execution_time_ms}ms (${resp.record_count} records)`;
        outputViewer.textContent = JSON.stringify(resp.records, null, 2);
      } catch (err) {
        timeBadge.textContent = 'Error';
        outputViewer.textContent = `// Error: ${err.message || 'Execution failed'}`;
      }
    },
  };

  window.App = App;
  App.init();
});
