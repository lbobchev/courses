import { Component, inject } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive, Router } from '@angular/router';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <header>
      <nav>
        <a routerLink="/" [routerLinkActiveOptions]="{exact: true}" routerLinkActive="active">Dashboard</a>
        <a routerLink="/tickets" routerLinkActive="active">Tickets</a>
        <span class="spacer"></span>
        @if (auth.isLoggedIn()) {
          <span class="user">Hello, {{ auth.currentUser()?.username }}</span>
          <a (click)="logout()" class="logout">Logout</a>
        } @else {
          <a routerLink="/login" routerLinkActive="active">Login</a>
        }
      </nav>
    </header>
    <main>
      <router-outlet />
    </main>
  `,
  styles: [`
    header { background: #1976d2; padding: 0.75rem 1rem; }
    nav { display: flex; gap: 1.5rem; max-width: 1200px; margin: 0 auto; align-items: center; }
    nav a { color: white; text-decoration: none; padding: 0.25rem 0.5rem; border-radius: 4px; cursor: pointer; }
    nav a:hover { background: rgba(255,255,255,0.15); }
    nav a.active { background: rgba(255,255,255,0.25); font-weight: 600; }
    .spacer { flex: 1; }
    .user { color: rgba(255,255,255,0.8); font-size: 0.9rem; }
    .logout { color: rgba(255,255,255,0.8); font-size: 0.9rem; }
    main { max-width: 1200px; margin: 1rem auto; padding: 0 1rem; }
  `]
})
export class AppComponent {
  auth = inject(AuthService);
  private router = inject(Router);

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
