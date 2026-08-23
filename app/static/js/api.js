/**
 * TechGraph API Client
 * Manages async communication with the FastAPI backend.
 */

const API = {
  baseUrl: '/api',

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    try {
      const response = await fetch(url, {
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
        ...options,
      });

      if (!response.ok) {
        let errorData;
        try {
          errorData = await response.json();
        } catch {
          errorData = { message: `HTTP Error ${response.status}: ${response.statusText}` };
        }
        const error = new Error(errorData.detail || errorData.message || 'Request failed');
        error.status = response.status;
        error.data = errorData;
        throw error;
      }

      return await response.json();
    } catch (error) {
      console.error(`[API Error] ${endpoint}:`, error);
      throw error;
    }
  },

  // Health
  async getHealth() {
    return this.request('/health');
  },

  // Stats
  async getStats() {
    return this.request('/stats');
  },

  // Search
  async search(query, label = '', limit = 20) {
    const params = new URLSearchParams({ q: query, limit });
    if (label) params.append('label', label);
    return this.request(`/search?${params.toString()}`);
  },

  // Entity Details & Ego Network
  async getEntity(entityId) {
    return this.request(`/entities/${encodeURIComponent(entityId)}`);
  },

  // Exploration Subgraph
  async getExplorationGraph(label = '', category = '', limit = 150) {
    const params = new URLSearchParams({ limit });
    if (label) params.append('label', label);
    if (category) params.append('category', category);
    return this.request(`/graph/explore?${params.toString()}`);
  },

  // Shortest Path
  async findPath(source, target) {
    const params = new URLSearchParams({ source, target });
    return this.request(`/path?${params.toString()}`);
  },

  // Recommendations
  async getRecommendations(techName, limit = 8) {
    return this.request(`/recommendations/${encodeURIComponent(techName)}?limit=${limit}`);
  },

  // Domain Bridges
  async getDomainBridges(domainA, domainB, limit = 10) {
    const params = new URLSearchParams({ domain_a: domainA, domain_b: domainB, limit });
    return this.request(`/analytics/bridges?${params.toString()}`);
  },

  // Ecosystems
  async getEcosystems(limit = 15) {
    return this.request(`/analytics/ecosystems?limit=${limit}`);
  },

  // Blast Radius Impact
  async getImpact(techName) {
    return this.request(`/analytics/impact/${encodeURIComponent(techName)}`);
  },

  // Cypher Showcase
  async getCypherShowcase() {
    return this.request('/cypher/showcase');
  },

  // Execute Cypher Query
  async executeCypher(queryId, params = {}) {
    return this.request('/cypher/execute', {
      method: 'POST',
      body: JSON.stringify({ query_id: queryId, params }),
    });
  },
};

window.API = API;
