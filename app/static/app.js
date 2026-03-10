const state = { query: '', level: null, category: null, selectedSkill: null, activeTab: 'skills' };
let debounceTimer = null;

const $ = id => document.getElementById(id);

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── Tab switching ──────────────────────────────────────────────────────────────

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.tab;
    state.activeTab = tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    $('tab-skills').style.display = tab === 'skills' ? 'flex' : 'none';
    $('tab-roles').style.display = tab === 'roles' ? 'flex' : 'none';
    $('search-input').style.display = tab === 'skills' ? '' : 'none';
    $('level-filter').style.display = tab === 'skills' ? '' : 'none';
    $('result-count').textContent = '';
  });
});

// ── Skills tab ────────────────────────────────────────────────────────────────

function buildParams() {
  const p = new URLSearchParams();
  if (state.query) p.set('q', state.query);
  if (state.level) p.set('level', state.level);
  if (state.category) p.set('category', state.category);
  return p.toString() ? '?' + p.toString() : '';
}

function levelBadge(n) {
  return `<span class="level-badge level-${n}" title="Level ${n}">${n}</span>`;
}

function renderSkills(skills) {
  const grid = $('skills-grid');
  $('loading').style.display = 'none';
  $('result-count').textContent = `${skills.length} skill${skills.length !== 1 ? 's' : ''}`;

  if (!skills.length) {
    grid.innerHTML = '<div class="empty-state">No skills match your search.</div>';
    return;
  }

  grid.innerHTML = skills.map(s => `
    <button class="skill-card${state.selectedSkill === s.code ? ' active' : ''}"
            data-code="${s.code}">
      <div class="skill-card-header">
        <span class="code-badge">${s.code}</span>
        <span class="skill-name">${s.label}</span>
      </div>
      <div class="skill-desc">${s.description}</div>
      <div class="skill-meta">
        <span class="skill-cat">${s.top_category ? s.top_category + ' › ' : ''}${s.subcategory}</span>
        <div class="level-badges">${s.levels_available.map(levelBadge).join('')}</div>
      </div>
    </button>
  `).join('');

  grid.querySelectorAll('.skill-card').forEach(card => {
    card.addEventListener('click', () => selectSkill(card.dataset.code));
  });
}

async function loadSkills() {
  try {
    const skills = await fetchJSON('/api/skills' + buildParams());
    renderSkills(skills);
  } catch (e) {
    $('skills-grid').innerHTML = '<div class="empty-state">Error loading skills.</div>';
  }
}

async function selectSkill(code) {
  state.selectedSkill = code;
  document.querySelectorAll('.skill-card').forEach(c => {
    c.classList.toggle('active', c.dataset.code === code);
  });

  const panel = $('detail-panel');
  panel.style.display = 'block';
  panel.innerHTML = '<div class="loading">Loading...</div>';

  try {
    const s = await fetchJSON(`/api/skills/${code}`);
    panel.innerHTML = `
      <button class="back-btn" id="close-detail-btn">← Back</button>
      <div class="detail-code">${s.code}</div>
      <h2>${s.label}</h2>
      <div class="detail-category">${s.top_category ? s.top_category + ' › ' : ''}${s.subcategory}</div>
      <div class="detail-description">${s.description}</div>
      ${s.notes ? `<div class="detail-notes">${s.notes}</div>` : ''}
      <div class="detail-levels-title">Level Descriptions</div>
      ${s.level_breakdowns.map(lb => `
        <details class="level-breakdown">
          <summary>
            ${levelBadge(lb.level)}
            Level ${lb.level} — ${lb.guiding_phrase}
          </summary>
          <div class="level-breakdown-body">${lb.description}</div>
        </details>
      `).join('')}
      ${s.url ? `<a class="detail-link" href="${s.url}" target="_blank" rel="noopener">View on SFIA online ↗</a>` : ''}
    `;
    panel.querySelector('#close-detail-btn').addEventListener('click', closeDetail);
  } catch (e) {
    panel.innerHTML = '<div class="empty-state">Could not load skill details.</div>';
  }
}

function closeDetail() {
  state.selectedSkill = null;
  $('detail-panel').style.display = 'none';
  document.querySelectorAll('.skill-card').forEach(c => c.classList.remove('active'));
}

async function loadCategories() {
  try {
    const cats = await fetchJSON('/api/categories');
    const tree = $('category-tree');
    tree.innerHTML = cats.map(cat => `
      <details>
        <summary>${cat.label}</summary>
        <div class="subcat-list">
          ${cat.subcategories.map(sub => `
            <button class="subcat-btn" data-slug="${sub.slug}">${sub.label}</button>
          `).join('')}
        </div>
      </details>
    `).join('');

    tree.querySelectorAll('.subcat-btn').forEach(btn => {
      btn.addEventListener('click', () => filterCategory(btn.dataset.slug, btn));
    });
  } catch (e) {
    console.error('Failed to load categories', e);
  }
}

function filterCategory(slug, btn) {
  if (state.category === slug) {
    state.category = null;
    btn.classList.remove('active');
    $('clear-category-btn').style.display = 'none';
  } else {
    document.querySelectorAll('.subcat-btn').forEach(b => b.classList.remove('active'));
    state.category = slug;
    btn.classList.add('active');
    $('clear-category-btn').style.display = 'block';
  }
  loadSkills();
}

$('clear-category-btn').addEventListener('click', () => {
  state.category = null;
  document.querySelectorAll('.subcat-btn').forEach(b => b.classList.remove('active'));
  $('clear-category-btn').style.display = 'none';
  loadSkills();
});

$('search-input').addEventListener('input', e => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    state.query = e.target.value.trim();
    loadSkills();
  }, 300);
});

$('level-filter').addEventListener('change', e => {
  state.level = e.target.value || null;
  loadSkills();
});

// ── Roles tab ─────────────────────────────────────────────────────────────────

const EXP_ORDER = ['entry', 'practitioner', 'senior', 'principal'];

async function loadRoles() {
  try {
    const roles = await fetchJSON('/api/roles');
    const list = $('roles-list');
    list.innerHTML = roles.map(r => `
      <button class="role-btn" data-id="${r.id}">
        <span class="role-icon">${r.icon}</span>
        <span class="role-title">${r.title}</span>
      </button>
    `).join('');

    list.querySelectorAll('.role-btn').forEach(btn => {
      btn.addEventListener('click', () => selectRole(btn.dataset.id, btn));
    });
  } catch (e) {
    console.error('Failed to load roles', e);
  }
}

async function selectRole(id, btn) {
  document.querySelectorAll('.role-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');

  $('roles-placeholder').style.display = 'none';
  const content = $('roles-content');
  content.style.display = 'block';
  content.innerHTML = '<div class="loading">Loading role skills...</div>';

  try {
    const role = await fetchJSON(`/api/roles/${id}`);
    content.innerHTML = `
      <div class="role-header">
        <h2>${role.icon} ${role.title}</h2>
        <p>${role.description}</p>
      </div>
      ${EXP_ORDER.map(exp => {
        const group = role.experience_groups[exp];
        if (!group.skills.length) return '';
        return `
          <div class="experience-section">
            <div class="experience-title">
              ${group.label}
              <span class="level-range">Levels ${group.level_range.join('–')}</span>
            </div>
            <div class="role-skills-grid">
              ${group.skills.map(s => `
                <button class="role-skill-card" data-code="${s.code}">
                  <div class="role-skill-header">
                    <span class="code-badge">${s.code}</span>
                    <span class="role-skill-name">${s.label}</span>
                  </div>
                  <div class="role-skill-desc">${s.description}</div>
                  <div class="relevant-levels">${s.relevant_levels.map(levelBadge).join('')}</div>
                </button>
              `).join('')}
            </div>
          </div>
        `;
      }).join('')}
    `;

    content.querySelectorAll('.role-skill-card').forEach(card => {
      card.addEventListener('click', () => {
        // Switch to skills tab and show detail
        document.querySelector('[data-tab="skills"]').click();
        selectSkill(card.dataset.code);
      });
    });
  } catch (e) {
    content.innerHTML = '<div class="empty-state">Could not load role details.</div>';
  }
}

// ── Init ──────────────────────────────────────────────────────────────────────
loadCategories();
loadSkills();
loadRoles();
