<script lang="ts">
  import { resolve } from '$app/paths';
  import { page } from '$app/state';
  import type { LayoutProps } from './$types';
  import '../app.css';
  import { getLanguage, TEXTS } from '#lib/language.ts';
  import { getTokenSheet } from '#lib/tokens.ts';

  let { children }: LayoutProps = $props();

  const language = $derived(getLanguage(page.route.id ?? page.url.pathname));
  const texts = $derived(TEXTS[language]);
  const home = $derived(language === 'de' ? resolve('/de') : resolve('/'));
  // the same page in the other language
  const other = $derived.by(() => {
    const { election } = page.params;
    const isGerman = language === 'en'; // where the switch leads
    if (page.route.id?.endsWith('/change') && election) {
      return isGerman
        ? resolve('/de/elections/[election]/change', { election })
        : resolve('/elections/[election]/change', { election });
    }
    if (election) {
      return isGerman
        ? resolve('/de/elections/[election]', { election })
        : resolve('/elections/[election]', { election });
    }
    if (page.route.id?.endsWith('/elections')) {
      return isGerman ? resolve('/de/elections') : resolve('/elections');
    }
    return isGerman ? resolve('/de') : resolve('/');
  });
  const elections = $derived(language === 'de' ? resolve('/de/elections') : resolve('/elections'));

  /** Remember a choice. Where the browser stores nothing it holds for this page only. */
  function remember(key: string, value: string): void {
    try {
      localStorage.setItem(key, value);
    } catch {
      // storage is switched off
    }
  }

  function switchTheme(): void {
    const root = document.documentElement;
    const isDark =
      root.dataset.theme === 'dark' ||
      (!root.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
    root.dataset.theme = isDark ? 'light' : 'dark';
    remember('theme', root.dataset.theme);
  }

  function switchLanguage(event: MouseEvent): void {
    event.preventDefault();
    remember('language', language === 'en' ? 'de' : 'en');
    // the chosen step or the changed law stays
    location.href = other + location.hash;
  }

  $effect(() => {
    document.documentElement.lang = language;
  });
</script>

<svelte:head>
  <!-- eslint-disable-next-line svelte/no-at-html-tags -- the sheet is our own -->
  {@html `<style>${getTokenSheet()}</style>`}
</svelte:head>

<header>
  <div class="bar">
    <a class="name" href={home}>wahlwerk</a>
    <nav aria-label={texts.site.pages}>
      <a href={elections} aria-current={page.route.id?.endsWith('/elections') ? 'page' : undefined}
        >{texts.site.elections}</a
      >
    </nav>
    <button class="theme" onclick={switchTheme}>
      <span class="to-dark">{texts.site.dark}</span><span class="to-light">{texts.site.light}</span>
    </button>
    <a class="language" href={other} hreflang={language === 'en' ? 'de' : 'en'} lang={language === 'en' ? 'de' : 'en'} onclick={switchLanguage}>{texts.site.other}</a>
  </div>
</header>
{@render children()}

<style>
  header {
    border-bottom: 1px solid var(--line);
    font-size: var(--size-list);
  }
  .bar {
    display: flex;
    align-items: center;
    gap: 24px;
    height: 52px;
    padding: 0 24px;
  }
  .name {
    font-weight: 600;
    text-decoration: none;
    line-height: 44px;
  }
  nav a {
    text-decoration: none;
    line-height: 44px;
  }
  .theme {
    margin-left: auto;
    text-decoration: underline;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
  }
  .theme,
  .language {
    display: grid;
    min-width: 44px;
    height: 44px;
    align-items: center;
    text-align: right;
    white-space: nowrap;
  }
  /* both words lie in one place, so the wider one keeps the room */
  .theme span {
    grid-area: 1 / 1;
  }
  .to-light {
    visibility: hidden;
  }
  :global([data-theme='dark']) .to-light {
    visibility: visible;
  }
  :global([data-theme='dark']) .to-dark {
    visibility: hidden;
  }
  @media (prefers-color-scheme: dark) {
    :global(:root:not([data-theme='light'])) .to-light {
      visibility: visible;
    }
    :global(:root:not([data-theme='light'])) .to-dark {
      visibility: hidden;
    }
  }
  @media (max-width: 820px) {
    .bar {
      gap: 16px;
      padding: 0 16px;
    }
  }
</style>
