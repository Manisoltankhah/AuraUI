/**
 * theme-settings.js
 * Drop-in theme picker for the Characters/Chat UI.
 * Works alongside the existing applyTheme() + saveUserSettings() in main.js.
 *
 * Usage:
 *   1. Include this file after main.js in your HTML.
 *   2. Call ThemeSettings.init() once the DOM is ready.
 *   3. Optionally open the panel with ThemeSettings.open() from a button/settings link.
 */

const ThemeSettings = (() => {
    const THEMES = [
        { id: 'midnight-galaxy',  label: 'Midnight Galaxy',  accent: '#c58aff', preview: 'radial-gradient(circle at 30% 20%, #160b2a, #010003)' },
        { id: 'gray-matter',      label: 'Gray Matter',      accent: '#7a9deb', preview: 'linear-gradient(145deg, #12121a, #050508)' },
        { id: 'silver-lining',    label: 'Silver Lining',    accent: '#8b9ff0', preview: 'linear-gradient(135deg, #141428, #05050c)' },
        { id: 'pure-glass',       label: 'Pure Glass',       accent: '#b590ff', preview: 'radial-gradient(circle at 40% 30%, #111128, #010104)' },
        { id: 'sunset-glow',      label: 'Sunset Glow',      accent: '#ff8faa', preview: 'linear-gradient(125deg, #240e14, #050103)' },
        { id: 'ocean-depths',     label: 'Ocean Depths',     accent: '#3ba7e0', preview: 'radial-gradient(circle at 20% 80%, #06202e, #010408)' },
        { id: 'aurora',           label: 'Aurora',           accent: '#5ad493', preview: 'radial-gradient(ellipse at 50% 40%, #15331f, #020804)' },
        { id: 'cherry-blossom',   label: 'Cherry Blossom',   accent: '#fc85bc', preview: 'linear-gradient(145deg, #2c1420, #080205)' },
        { id: 'golden-hour',      label: 'Golden Hour',      accent: '#f5b54a', preview: 'radial-gradient(circle at 70% 30%, #2c1a06, #040100)' },
        { id: 'neon-nights',      label: 'Neon Nights',      accent: '#e25eff', preview: 'radial-gradient(circle at 30% 10%, #1a0536, #000001)' },
        { id: 'emerald-forest',   label: 'Emerald Forest',   accent: '#4bc97a', preview: 'radial-gradient(ellipse at 40% 60%, #173325, #020603)' },
        { id: 'sapphire-ice',     label: 'Sapphire Ice',     accent: '#66aaf0', preview: 'linear-gradient(120deg, #0e1f38, #010308)' },
        { id: 'lavender-dream',   label: 'Lavender Dream',   accent: '#d49eff', preview: 'radial-gradient(circle at 70% 20%, #231840, #03010a)' },
    ];

    let panel = null;

    function currentTheme() {
        // Read from existing userSettings if available
        if (typeof userSettings !== 'undefined' && userSettings.theme) {
            return userSettings.theme;
        }
        // Fallback: detect from body class
        const cls = [...document.body.classList].find(c => c.startsWith('theme-'));
        return cls ? cls.replace('theme-', '') : 'midnight-galaxy';
    }

    function buildPanel() {
        // Overlay
        const overlay = document.createElement('div');
        overlay.id = 'theme-settings-overlay';
        overlay.style.cssText = `
            display:none; position:fixed; inset:0; z-index:9999;
            background:rgba(0,0,0,0.75); backdrop-filter:blur(6px);
            align-items:center; justify-content:center;
        `;
        overlay.addEventListener('click', e => { if (e.target === overlay) close(); });

        // Modal
        const modal = document.createElement('div');
        modal.style.cssText = `
            background:var(--bg-card, rgba(20,20,30,0.95));
            backdrop-filter:blur(20px);
            border:1px solid var(--border-color, rgba(255,255,255,0.1));
            border-radius:24px;
            padding:28px;
            width:520px; max-width:92vw; max-height:85vh;
            overflow-y:auto;
            color:var(--text-primary,#f0f0f8);
            font-family:var(--font-family,sans-serif);
            box-shadow:0 24px 60px rgba(0,0,0,0.5);
        `;

        // Header
        const header = document.createElement('div');
        header.style.cssText = 'display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;';
        header.innerHTML = `
            <div>
                <h3 style="margin:0;font-size:18px;font-weight:700;">Appearance</h3>
                <p style="margin:4px 0 0;font-size:13px;color:var(--text-muted,#8a8aa0);">Choose a theme for your interface</p>
            </div>
            <button id="theme-panel-close" style="
                background:rgba(255,255,255,0.06); border:1px solid var(--border-color,rgba(255,255,255,0.1));
                border-radius:50%; width:32px; height:32px; display:flex; align-items:center;
                justify-content:center; cursor:pointer; color:var(--text-muted,#8a8aa0);
                font-size:18px; transition:all 0.15s; line-height:1;
            ">×</button>
        `;

        // Grid
        const grid = document.createElement('div');
        grid.id = 'theme-grid';
        grid.style.cssText = 'display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:12px;';

        const active = currentTheme();

        THEMES.forEach(t => {
            const card = document.createElement('button');
            card.dataset.themeId = t.id;
            card.style.cssText = `
                background:${t.preview}; border-radius:14px; border:2px solid ${t.id === active ? t.accent : 'rgba(255,255,255,0.08)'};
                padding:0; cursor:pointer; overflow:hidden; transition:all 0.2s;
                box-shadow:${t.id === active ? `0 0 0 3px ${t.accent}55` : 'none'};
                position:relative; aspect-ratio:16/9;
            `;

            card.innerHTML = `
                <div style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;padding:8px 10px;
                            background:linear-gradient(to top,rgba(0,0,0,0.7) 0%,transparent 60%);">
                    <div style="display:flex;align-items:center;gap:6px;">
                        <div style="width:10px;height:10px;border-radius:50%;background:${t.accent};flex-shrink:0;
                                    box-shadow:0 0 6px ${t.accent};"></div>
                        <span style="font-size:11px;font-weight:600;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${t.label}</span>
                    </div>
                </div>
                ${t.id === active ? `<div style="position:absolute;top:6px;right:6px;background:${t.accent};
                    border-radius:50%;width:18px;height:18px;display:flex;align-items:center;justify-content:center;
                    font-size:11px;color:white;">✓</div>` : ''}
            `;

            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-2px)';
                card.style.boxShadow = `0 0 0 2px ${t.accent}88, 0 8px 20px rgba(0,0,0,0.4)`;
            });
            card.addEventListener('mouseleave', () => {
                card.style.transform = '';
                card.style.boxShadow = t.id === currentTheme() ? `0 0 0 3px ${t.accent}55` : 'none';
            });

            card.addEventListener('click', () => selectTheme(t.id));
            grid.appendChild(card);
        });

        modal.appendChild(header);
        modal.appendChild(grid);
        overlay.appendChild(modal);

        // Close button
        header.querySelector('#theme-panel-close').addEventListener('click', close);

        return overlay;
    }

    function selectTheme(id) {
        // Apply via existing main.js function if available
        if (typeof applyTheme === 'function') {
            applyTheme(id);
        } else {
            document.body.className = '';
            if (id && id !== 'dark') document.body.classList.add('theme-' + id);
        }

        // Persist via existing main.js function if available
        if (typeof saveUserSettings === 'function') {
            saveUserSettings({ theme: id });
        } else {
            localStorage.setItem('theme', id);
        }

        // Refresh card selection indicators
        const grid = document.getElementById('theme-grid');
        if (!grid) return;
        grid.querySelectorAll('button[data-theme-id]').forEach(card => {
            const t = THEMES.find(x => x.id === card.dataset.themeId);
            if (!t) return;
            const isActive = card.dataset.themeId === id;
            card.style.border = `2px solid ${isActive ? t.accent : 'rgba(255,255,255,0.08)'}`;
            card.style.boxShadow = isActive ? `0 0 0 3px ${t.accent}55` : 'none';

            // Update/remove checkmark
            const existingCheck = card.querySelector('.theme-check');
            if (isActive && !existingCheck) {
                const check = document.createElement('div');
                check.className = 'theme-check';
                check.style.cssText = `position:absolute;top:6px;right:6px;background:${t.accent};
                    border-radius:50%;width:18px;height:18px;display:flex;align-items:center;
                    justify-content:center;font-size:11px;color:white;`;
                check.textContent = '✓';
                card.appendChild(check);
            } else if (!isActive && existingCheck) {
                existingCheck.remove();
            }
        });
    }

    function open() {
        if (!panel) {
            panel = buildPanel();
            document.body.appendChild(panel);
        }
        panel.style.display = 'flex';
        // Re-sync active state every time we open
        const active = currentTheme();
        if (panel) {
            panel.querySelectorAll('button[data-theme-id]').forEach(card => {
                const t = THEMES.find(x => x.id === card.dataset.themeId);
                if (!t) return;
                const isActive = card.dataset.themeId === active;
                card.style.border = `2px solid ${isActive ? t.accent : 'rgba(255,255,255,0.08)'}`;
                card.style.boxShadow = isActive ? `0 0 0 3px ${t.accent}55` : 'none';
            });
        }
    }

    function close() {
        if (panel) panel.style.display = 'none';
    }

    function init() {
        // Wire up any button with data-open-theme-settings
        document.querySelectorAll('[data-open-theme-settings]').forEach(btn => {
            btn.addEventListener('click', open);
        });

        // Also check for a theme-select <select> already in the DOM (from main.js modal)
        // and keep it in sync
        const existingSelect = document.getElementById('theme-select');
        if (existingSelect) {
            // Inject our options if the select is empty or lacks our themes
            if (existingSelect.options.length === 0) {
                THEMES.forEach(t => {
                    const opt = document.createElement('option');
                    opt.value = t.id;
                    opt.textContent = t.label;
                    existingSelect.appendChild(opt);
                });
            }
        }

        // Restore theme from localStorage if saveUserSettings is unavailable
        if (typeof loadUserSettings !== 'function') {
            const saved = localStorage.getItem('theme');
            if (saved) selectTheme(saved);
        }
    }

    return { init, open, close, selectTheme, THEMES };
})();

// Auto-init on DOMContentLoaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => ThemeSettings.init());
} else {
    ThemeSettings.init();
}
