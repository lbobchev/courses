import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { Ticket, TICKET_STATUS_OPTIONS } from './ticket.model';

@Component({
  selector: 'app-ticket-list',
  imports: [RouterLink, FormsModule],
  template: `
    <div class="header">
      <h2>Tickets</h2>
      <a routerLink="/tickets/new" class="btn">+ New Ticket</a>
    </div>

    <div class="filters">
      <input
        type="text"
        placeholder="Search tickets..."
        [ngModel]="searchTerm()"
        (ngModelChange)="searchTerm.set($event)"
        class="search-input"
      />
      <div class="status-filters">
        <button (click)="statusFilter.set(null)" [class.active]="!statusFilter()">All</button>
        @for (status of TICKET_STATUS_OPTIONS; track status) {
          <button (click)="statusFilter.set(status)" [class.active]="statusFilter() === status" class="status-{{ status }}">
            {{ status }}
          </button>
        }
      </div>
    </div>

    @if (filteredTickets().length > 0) {
      <div class="tickets">
        @for (ticket of filteredTickets(); track ticket.id) {
          <a [routerLink]="['/tickets', ticket.id]" class="ticket-card">
            <div class="card-header">
              <h3>{{ ticket.title }}</h3>
              <div class="badges">
                <span class="badge status-{{ ticket.status }}">{{ ticket.status }}</span>
                <span class="badge priority-{{ ticket.priority }}">{{ ticket.priority }}</span>
              </div>
            </div>
            <p class="description">{{ ticket.description }}</p>
            <div class="card-footer">
              <span class="assignee">{{ ticket.assignee }}</span>
              <span class="date">{{ ticket.updatedAt }}</span>
            </div>
          </a>
        }
      </div>
    } @else {
      <div class="empty">
        <p>No tickets found.</p>
      </div>
    }
  `,
  styles: [`
    .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
    .header h2 { margin: 0; }
    .btn { padding: 0.5rem 1rem; background: #1976d2; color: white; border-radius: 4px; text-decoration: none; }
    .btn:hover { background: #1565c0; text-decoration: none; }
    .filters { margin-bottom: 1rem; }
    .search-input { width: 100%; padding: 0.6rem; border: 1px solid #ddd; border-radius: 6px; margin-bottom: 0.5rem; font-size: 0.95rem; }
    .status-filters { display: flex; gap: 0.35rem; flex-wrap: wrap; }
    .status-filters button { padding: 0.3rem 0.6rem; border: 1px solid #ddd; border-radius: 12px; cursor: pointer; background: white; font-size: 0.8rem; text-transform: capitalize; }
    .status-filters button.active { color: white; border-color: transparent; }
    .tickets { display: grid; gap: 0.75rem; }
    .ticket-card { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); text-decoration: none; color: inherit; display: block; transition: box-shadow 0.2s; }
    .ticket-card:hover { box-shadow: 0 2px 8px rgba(0,0,0,0.15); text-decoration: none; }
    .card-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.5rem; }
    .card-header h3 { margin: 0; font-size: 1rem; }
    .badges { display: flex; gap: 0.35rem; flex-shrink: 0; }
    .badge { padding: 0.15rem 0.5rem; border-radius: 10px; font-size: 0.75rem; font-weight: 600; text-transform: capitalize; }
    .status-open { background: #e3f2fd; color: #1565c0; }
    .status-in-progress { background: #fff3e0; color: #e65100; }
    .status-resolved { background: #e8f5e9; color: #2e7d32; }
    .status-closed { background: #f3e5f5; color: #7b1fa2; }
    .priority-critical { background: #ffebee; color: #c62828; }
    .priority-high { background: #fff3e0; color: #e65100; }
    .priority-medium { background: #fffde7; color: #f57f17; }
    .priority-low { background: #e8f5e9; color: #2e7d32; }
    .description { color: #666; font-size: 0.85rem; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .card-footer { display: flex; justify-content: space-between; margin-top: 0.5rem; font-size: 0.8rem; color: #999; }
    .empty { text-align: center; padding: 2rem; color: #999; background: white; border-radius: 8px; }
  `]
})
export class TicketListComponent {
  readonly TICKET_STATUS_OPTIONS = TICKET_STATUS_OPTIONS;
  searchTerm = signal('');
  statusFilter = signal<string | null>(null);

  private allTickets = signal<Ticket[]>(MOCK_TICKETS);

  filteredTickets = computed(() => {
    let tickets = this.allTickets();
    const term = this.searchTerm().toLowerCase();
    if (term) {
      tickets = tickets.filter(t =>
        t.title.toLowerCase().includes(term) ||
        t.description.toLowerCase().includes(term) ||
        t.assignee.toLowerCase().includes(term)
      );
    }
    const status = this.statusFilter();
    if (status) {
      tickets = tickets.filter(t => t.status === status);
    }
    return tickets;
  });
}

const MOCK_TICKETS: Ticket[] = [
  { id: 1, title: 'Login page broken', description: 'Users cannot log in on mobile Safari', status: 'open', priority: 'critical', assignee: 'Alice', createdAt: '2026-06-10', updatedAt: '2026-06-10' },
  { id: 2, title: 'Add dark mode', description: 'Implement dark mode toggle for the dashboard', status: 'in-progress', priority: 'medium', assignee: 'Bob', createdAt: '2026-06-09', updatedAt: '2026-06-11' },
  { id: 3, title: 'Update dependencies', description: 'Bump Angular to v21 and migrate to new APIs', status: 'open', priority: 'low', assignee: 'Alice', createdAt: '2026-06-08', updatedAt: '2026-06-08' },
  { id: 4, title: 'API rate limiting', description: 'Add rate limiting to public API endpoints', status: 'resolved', priority: 'high', assignee: 'Bob', createdAt: '2026-06-07', updatedAt: '2026-06-12' },
  { id: 5, title: 'Performance regression', description: 'Dashboard loads 3s slower than baseline', status: 'in-progress', priority: 'high', assignee: 'Charlie', createdAt: '2026-06-06', updatedAt: '2026-06-11' },
  { id: 6, title: 'Write unit tests', description: 'Increase test coverage for ticket module', status: 'open', priority: 'medium', assignee: 'Charlie', createdAt: '2026-06-05', updatedAt: '2026-06-05' }
];
