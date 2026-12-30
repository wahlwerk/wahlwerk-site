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
  // the same page in the other language: the same route with or without the folder
  const other = $derived.by(() => {
    const route = (page.route.id ?? '/').replace(/^\/de(?=\/|$)/, '') || '/';
    const id = language === 'en' ? `/de${route === '/' ? '' : route}` : route;
    return resolve(id as '/laws/[law]', page.params as { law: string });
  });
  const links = $derived(
    (['elections', 'laws', 'try', 'archive'] as const).map((name) => ({
      name,
      to: language === 'de' ? resolve(`/de/${name}`) : resolve(`/${name}`)
    }))
  );
  /** The part of the site a page belongs to. */
  const part = $derived(page.route.id?.replace(/^\/de(?=\/)/, '').split('/')[1]);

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
      {#each links as { name, to } (name)}
        <a href={to} aria-current={part === name ? 'page' : undefined}>{texts.site[name]}</a>
      {/each}
    </nav>
    <a class="legal" href={language === 'de' ? resolve('/de/impressum') : resolve('/impressum')} aria-current={part === 'impressum' ? 'page' : undefined}>{texts.site.impressum}</a>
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
  nav {
    display: flex;
    gap: inherit;
  }
  nav a {
    text-decoration: none;
    line-height: 44px;
    white-space: nowrap;
  }
  nav a[aria-current] {
    text-decoration: underline;
    text-underline-offset: 6px;
    text-decoration-thickness: 2px;
  }
  .legal {
    margin-left: auto;
    line-height: 44px;
    white-space: nowrap;
  }
  .theme {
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
  /* the parts of the site get a line of their own */
  @media (max-width: 560px) {
    .bar {
      flex-wrap: wrap;
      gap: 0 16px;
      height: auto;
    }
    nav {
      order: 1;
      width: 100%;
      gap: 24px;
    }
  }
</style>
