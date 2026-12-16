import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-dashboard',
  imports: [RouterLink],
  template: `
    <h2>Dashboard</h2>

    <div class="stats">
      <!-- TODO: Display ticket statistics using @for -->
      <!-- TODO: Show counts by status and priority -->
    </div>

    <!-- TODO: Add link to create new ticket -->
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1rem; }
    .stat-card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .stat-card .value { font-size: 2rem; font-weight: bold; }
    .stat-card .label { color: #666; margin-top: 0.25rem; }
    .btn { display: inline-block; margin-top: 1rem; padding: 0.75rem 1.5rem; background: #1976d2; color: white; border-radius: 4px; text-decoration: none; }
  `]
})
export class DashboardComponent {
  // TODO: Inject TicketService (or use mock data)
  // TODO: Create computed signals for statistics
  // TODO: Display loading/error states
}
