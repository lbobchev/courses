import { RenderMode, ServerRoute } from '@angular/ssr';

export const serverRoutes: ServerRoute[] = [
  { path: 'dashboard', renderMode: RenderMode.Prerender },
  { path: 'login', renderMode: RenderMode.Server },
  { path: 'tickets/**', renderMode: RenderMode.Client },
  { path: '**', renderMode: RenderMode.Server }
];
