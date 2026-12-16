import { Component } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <nav>
      <a routerLink="/products" routerLinkActive="active" [routerLinkActiveOptions]="{exact: true}">Products</a>
      <a routerLink="/cart" routerLinkActive="active">Cart</a>
    </nav>
    <router-outlet />
  `,
  styles: [`
    nav { display: flex; gap: 1rem; margin-bottom: 1rem; padding: 0.5rem 0; border-bottom: 2px solid #1976d2; }
    nav a { text-decoration: none; color: #1976d2; font-weight: 500; padding: 0.25rem 0.5rem; border-radius: 4px; }
    nav a:hover { background: #e3f2fd; }
    nav a.active { background: #1976d2; color: white; }
  `]
})
export class AppComponent {}
