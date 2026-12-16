import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Ticket } from './ticket.model';

@Component({
  selector: 'app-ticket-list',
  imports: [RouterLink],
  template: `
    <div class="header">
      <h2>Tickets</h2>
      <a routerLink="/tickets/new" class="btn">New Ticket</a>
    </div>

    <!-- TODO: Add search input with debounced filtering -->

    <!-- TODO: Add status/priority filter buttons -->

    <!-- TODO: Display ticket list with @for -->
    <!-- - Show title, status badge, priority badge, assignee -->
    <!-- - RouterLink to detail page -->

    <!-- TODO: Add @empty block -->

    <!-- TODO: Show loading state -->
    <!-- TODO: Show error state with retry button -->
  `,
  styles: [`
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
    .header h2 { margin: 0; }
    .btn { padding: 0.5rem 1rem; background: #1976d2; color: white; border-radius: 4px; text-decoration: none; }
  `]
})
export class TicketListComponent {
  // TODO: Use httpResource() or resource() to fetch tickets
  // TODO: Add search filtering with signals
  // TODO: Add status/priority filter
  // TODO: Handle loading, error, empty states
}
