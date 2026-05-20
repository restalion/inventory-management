<template>
  <!-- Mobile backdrop: only shown when drawer is open on small screens -->
  <div
    v-if="mobileOpen"
    class="sidebar-backdrop"
    @click="closeMobile"
  />

  <aside
    class="sidebar"
    :class="{
      'sidebar--collapsed': isCollapsed,
      'sidebar--mobile-open': mobileOpen,
      'sidebar--mobile-hidden': !mobileOpen && isMobile
    }"
  >
    <!-- Logo area -->
    <div class="sidebar__logo">
      <span v-if="!isCollapsed" class="sidebar__logo-full">
        <span class="sidebar__logo-name">{{ t('nav.companyName') }}</span>
        <span class="sidebar__logo-sub">{{ t('nav.subtitle') }}</span>
      </span>
      <!-- Collapsed: show initials as a compact mark -->
      <span v-else class="sidebar__logo-initials" title="Catalyst Components">CC</span>
    </div>

    <!-- Collapse toggle button (chevron direction indicates action) -->
    <button
      class="sidebar__toggle"
      :aria-label="isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
      @click="toggleCollapsed"
    >
      <!-- Chevron-left when expanded (clicking will collapse), chevron-right when collapsed -->
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <polyline v-if="!isCollapsed" points="15 18 9 12 15 6" />
        <polyline v-else points="9 18 15 12 9 6" />
      </svg>
    </button>

    <!-- Navigation links -->
    <nav class="sidebar__nav">
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="sidebar__link"
        :class="{ 'sidebar__link--active': isActive(item.to) }"
        :title="isCollapsed ? item.label : undefined"
        @click="closeMobileOnNav"
      >
        <!-- Icon wrapper keeps hit-target consistent in both modes -->
        <span class="sidebar__icon" v-html="item.icon" />
        <span v-if="!isCollapsed" class="sidebar__label">{{ item.label }}</span>
      </router-link>
    </nav>

    <!-- Bottom utilities: LanguageSwitcher + ProfileMenu.
         We don't pass a 'collapsed' prop — the sidebar's overflow:hidden
         clips the text labels automatically when width is 64px.
         The wrapper div matches the nav-link padding so items align with icons. -->
    <div class="sidebar__footer">
      <div class="sidebar__footer-item" :title="isCollapsed ? t('language.selectLanguage') : undefined">
        <LanguageSwitcher />
      </div>
      <div class="sidebar__footer-item" :title="isCollapsed ? t('profile.profileDetails') : undefined">
        <ProfileMenu
          @show-profile-details="$emit('show-profile-details')"
          @show-tasks="$emit('show-tasks')"
        />
      </div>
    </div>
  </aside>

  <!-- Hamburger button: only visible on mobile, lives outside the sidebar so it's always reachable -->
  <button
    class="sidebar__hamburger"
    aria-label="Open navigation"
    @click="mobileOpen = true"
  >
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <line x1="3" y1="6" x2="21" y2="6" />
      <line x1="3" y1="12" x2="21" y2="12" />
      <line x1="3" y1="18" x2="21" y2="18" />
    </svg>
  </button>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

// Breakpoint constants — centralised here so they stay in sync with CSS media queries
const BP_MOBILE = 640    // px: below this the sidebar becomes a drawer
const BP_WIDE   = 1024   // px: at this width the sidebar auto-expands

export default {
  name: 'Sidebar',
  components: { LanguageSwitcher, ProfileMenu },
  emits: ['show-profile-details', 'show-tasks'],
  setup() {
    const route  = useRoute()
    const { t }  = useI18n()

    // ── Collapsed state ───────────────────────────────────────────────────────
    // We persist this in localStorage so the user's preference survives page
    // reloads.  We read it once on mount; writes happen inside toggleCollapsed.
    const isCollapsed = ref(false)
    const mobileOpen  = ref(false)

    // isMobile drives whether the sidebar is in drawer-mode vs always-visible
    const isMobile = ref(false)

    const updateBreakpoint = () => {
      const w = window.innerWidth
      isMobile.value = w < BP_MOBILE

      // On medium screens (640–1023 px) auto-collapse unless the user has
      // previously explicitly expanded it (i.e. stored key is 'false').
      if (w >= BP_MOBILE && w < BP_WIDE) {
        const stored = localStorage.getItem('sidebar-collapsed')
        // Only auto-collapse if the user hasn't explicitly said "expanded"
        if (stored !== 'false') {
          isCollapsed.value = true
        }
      }

      // On wide screens restore user preference (default: expanded)
      if (w >= BP_WIDE) {
        const stored = localStorage.getItem('sidebar-collapsed')
        isCollapsed.value = stored === 'true'
      }

      // Close mobile drawer whenever we resize out of mobile territory
      if (w >= BP_MOBILE) {
        mobileOpen.value = false
      }
    }

    onMounted(() => {
      // Read stored preference before the first render to avoid flicker
      const stored = localStorage.getItem('sidebar-collapsed')
      if (stored !== null) {
        isCollapsed.value = stored === 'true'
      }
      updateBreakpoint()
      window.addEventListener('resize', updateBreakpoint)
    })

    onUnmounted(() => {
      window.removeEventListener('resize', updateBreakpoint)
    })

    const toggleCollapsed = () => {
      isCollapsed.value = !isCollapsed.value
      // Persist so the choice survives navigation / reload
      localStorage.setItem('sidebar-collapsed', String(isCollapsed.value))
    }

    const closeMobile = () => { mobileOpen.value = false }

    // Close the mobile drawer when the user taps a nav link (route change)
    const closeMobileOnNav = () => {
      if (isMobile.value) mobileOpen.value = false
    }

    // ── Active-link helper ────────────────────────────────────────────────────
    // Overview is special: "/" would also match "/inventory" with startsWith,
    // so we do an exact match for it and startsWith for the rest.
    const isActive = (to) => {
      if (to === '/') return route.path === '/'
      return route.path.startsWith(to)
    }

    // ── Nav items with inline SVG icons (Heroicons outline style, 24px grid) ──
    const navItems = computed(() => [
      {
        to: '/',
        label: t('nav.overview'),
        // Grid / dashboard icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="3" width="7" height="7" rx="1"/>
          <rect x="14" y="3" width="7" height="7" rx="1"/>
          <rect x="3" y="14" width="7" height="7" rx="1"/>
          <rect x="14" y="14" width="7" height="7" rx="1"/>
        </svg>`
      },
      {
        to: '/inventory',
        label: t('nav.inventory'),
        // Package / box icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="21 8 21 21 3 21 3 8"/>
          <rect x="1" y="3" width="22" height="5" rx="1"/>
          <line x1="10" y1="12" x2="14" y2="12"/>
        </svg>`
      },
      {
        to: '/orders',
        label: t('nav.orders'),
        // Clipboard-list icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/>
          <rect x="9" y="3" width="6" height="4" rx="1"/>
          <line x1="9" y1="12" x2="15" y2="12"/>
          <line x1="9" y1="16" x2="13" y2="16"/>
        </svg>`
      },
      {
        to: '/restocking',
        label: t('nav.restocking'),
        // Refresh / arrow-cycle icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="23 4 23 10 17 10"/>
          <polyline points="1 20 1 14 7 14"/>
          <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"/>
          <path d="M20.49 15a9 9 0 0 1-14.85 3.36L1 14"/>
        </svg>`
      },
      {
        to: '/spending',
        label: t('nav.finance'),
        // Dollar / currency icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <line x1="12" y1="1" x2="12" y2="23"/>
          <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
        </svg>`
      },
      {
        to: '/demand',
        label: t('nav.demandForecast'),
        // Trending-up icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/>
          <polyline points="17 6 23 6 23 12"/>
        </svg>`
      },
      {
        to: '/reports',
        label: 'Reports',
        // Document / file-text icon
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="16" y1="13" x2="8" y2="13"/>
          <line x1="16" y1="17" x2="8" y2="17"/>
          <line x1="10" y1="9" x2="8" y2="9"/>
        </svg>`
      }
    ])

    return {
      t,
      isCollapsed,
      isMobile,
      mobileOpen,
      navItems,
      isActive,
      toggleCollapsed,
      closeMobile,
      closeMobileOnNav
    }
  }
}
</script>

<style scoped>
/* ── Variables ───────────────────────────────────────────────────────────── */
.sidebar {
  --sidebar-width-expanded:  220px;
  --sidebar-width-collapsed: 64px;
  --sidebar-bg:              #ffffff;
  --sidebar-border:          #e2e8f0;
  --sidebar-text:            #64748b;
  --sidebar-text-active:     #2563eb;
  --sidebar-bg-active:       #eff6ff;
  --sidebar-bg-hover:        #f1f5f9;
  --sidebar-transition:      200ms ease;
}

/* ── Shell ───────────────────────────────────────────────────────────────── */
.sidebar {
  position: fixed;
  top: 0;
  left: 0;
  height: 100vh;
  width: var(--sidebar-width-expanded);
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  box-shadow: 1px 0 4px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  z-index: 200;
  /* Width transition drives the collapse animation */
  transition: width var(--sidebar-transition), transform var(--sidebar-transition);
  overflow: hidden; /* clip labels that slide out during collapse */
}

.sidebar--collapsed {
  width: var(--sidebar-width-collapsed);
}

/* ── Mobile states ───────────────────────────────────────────────────────── */
/* On mobile the sidebar starts off-screen (translateX) and slides in */
.sidebar--mobile-hidden {
  transform: translateX(-100%);
}

.sidebar--mobile-open {
  transform: translateX(0);
  /* Mobile drawer is always full-label width regardless of collapsed flag */
  width: var(--sidebar-width-expanded);
}

/* ── Backdrop ────────────────────────────────────────────────────────────── */
.sidebar-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.4);
  z-index: 199; /* just below sidebar (200) */
  /* Fade-in handled by v-if; no transition needed — instant close on tap */
}

/* ── Logo ────────────────────────────────────────────────────────────────── */
.sidebar__logo {
  display: flex;
  align-items: center;
  padding: 1.25rem 1rem 1rem;
  min-height: 64px;
  border-bottom: 1px solid var(--sidebar-border);
  overflow: hidden;
  white-space: nowrap;
}

.sidebar__logo-full {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
  overflow: hidden;
}

.sidebar__logo-name {
  font-size: 0.9375rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar__logo-sub {
  font-size: 0.6875rem;
  color: #94a3b8;
  font-weight: 400;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar__logo-initials {
  font-size: 0.9375rem;
  font-weight: 700;
  color: #2563eb;
  letter-spacing: -0.02em;
  /* Centre the initials in the collapsed icon column */
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
}

/* ── Collapse toggle ─────────────────────────────────────────────────────── */
.sidebar__toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  margin: 0.75rem auto 0.25rem;
  border: 1px solid var(--sidebar-border);
  border-radius: 6px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  flex-shrink: 0;
  transition: background var(--sidebar-transition), color var(--sidebar-transition);
}

.sidebar__toggle:hover {
  background: var(--sidebar-bg-hover);
  color: #0f172a;
}

.sidebar__toggle svg {
  width: 14px;
  height: 14px;
}

/* ── Nav ─────────────────────────────────────────────────────────────────── */
.sidebar__nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0.5rem 0.5rem;
  overflow-y: auto;
  overflow-x: hidden;
}

.sidebar__link {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.625rem 0.75rem;
  border-radius: 7px;
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 500;
  white-space: nowrap;
  transition: background var(--sidebar-transition), color var(--sidebar-transition);
  /* Prevent link from wrapping when label is hidden; overflow hides it cleanly */
  overflow: hidden;
}

.sidebar__link:hover {
  background: var(--sidebar-bg-hover);
  color: #0f172a;
}

.sidebar__link--active {
  background: var(--sidebar-bg-active);
  color: var(--sidebar-text-active);
}

.sidebar__icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 20px;
  height: 20px;
}

.sidebar__icon :deep(svg) {
  width: 20px;
  height: 20px;
}

.sidebar__label {
  overflow: hidden;
  text-overflow: ellipsis;
  /* Fade-out effect as the sidebar collapses rather than a hard clip */
  transition: opacity var(--sidebar-transition);
}

/* ── Footer ──────────────────────────────────────────────────────────────── */
.sidebar__footer {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0.5rem;
  border-top: 1px solid var(--sidebar-border);
}

/* Each footer item stretches to the sidebar width.
   overflow:hidden clips the button text when collapsed, mirroring how
   nav labels are clipped — no prop changes needed in child components. */
.sidebar__footer-item {
  overflow: hidden;
  border-radius: 7px;
}

/* Force the child buttons (language-button, profile-button) to fill the
   available width so they align with nav items. We target via :deep since
   these come from child component scoped styles. */
.sidebar__footer-item :deep(.language-button),
.sidebar__footer-item :deep(.profile-button) {
  width: 100%;
  border: none;
  background: transparent;
  border-radius: 7px;
  transition: background 200ms ease, color 200ms ease;
}

.sidebar__footer-item :deep(.language-button):hover,
.sidebar__footer-item :deep(.profile-button):hover {
  background: var(--sidebar-bg-hover);
}

/* Dropdowns from footer items must open upward — opening downward would clip
   below the viewport since the footer is at the bottom of the sidebar. */
.sidebar__footer-item :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + 0.5rem);
  /* Left-align with the sidebar content rather than right-align to button */
  right: auto;
  left: 0;
  min-width: 200px;
}

/* ── Hamburger (mobile only) ─────────────────────────────────────────────── */
.sidebar__hamburger {
  display: none; /* hidden by default; shown via media query below */
  position: fixed;
  top: 0.875rem;
  left: 0.875rem;
  z-index: 198; /* below backdrop (199) and sidebar (200) */
  width: 40px;
  height: 40px;
  align-items: center;
  justify-content: center;
  background: white;
  border: 1px solid var(--sidebar-border);
  border-radius: 8px;
  color: #475569;
  cursor: pointer;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
}

.sidebar__hamburger svg {
  width: 20px;
  height: 20px;
}

/* ── Responsive breakpoints ──────────────────────────────────────────────── */

/* Medium: 640–1023px — sidebar is visible but auto-collapsed
   (width is handled by the .sidebar--collapsed class applied in JS) */

/* Mobile: <640px — sidebar hides and hamburger appears */
@media (max-width: 639px) {
  .sidebar__hamburger {
    display: flex;
  }
}
</style>
