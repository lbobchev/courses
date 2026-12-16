import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <header>
      <nav>
        <a routerLink="/" [routerLinkActiveOptions]="{exact: true}" routerLinkActive="active">Dashboard</a>
        <a routerLink="/tickets" routerLinkActive="active">Tickets</a>
        <!-- TODO: Show login/logout based on auth state -->
      </nav>
    </header>
    <main>
      <router-outlet />
    </main>
  `,
  styles: [`
    header { background: #1976d2; padding: 0.75rem 1rem; }
    nav { display: flex; gap: 1.5rem; max-width: 1200px; margin: 0 auto; }
    nav a { color: white; text-decoration: none; padding: 0.25rem 0.5rem; border-radius: 4px; }
    nav a:hover { background: rgba(255,255,255,0.15); }
    nav a.active { background: rgba(255,255,255,0.25); font-weight: 600; }
    main { max-width: 1200px; margin: 1rem auto; padding: 0 1rem; }
  `]
})
export class AppComponent {
  // TODO: Inject AuthService to check login state
}
