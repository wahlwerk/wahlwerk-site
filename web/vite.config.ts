import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// The folder of the host the site stands in, such as wahlwerk-site; not set at its root. It has
// no slash, because Git Bash turns a value that starts with one into a Windows path.
const folder = process.env.BASE_FOLDER;
const base: '' | `/${string}` = folder ? `/${folder}` : '';

export default defineConfig({
  plugins: [
    sveltekit({
      compilerOptions: { runes: true },
      // Every page is written as finished HTML. An unknown address gets 404.html.
      adapter: adapter({ fallback: '404.html' }),
      paths: { base }
    })
  ]
});
