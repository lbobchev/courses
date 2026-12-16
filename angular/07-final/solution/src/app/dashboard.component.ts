import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Ticket, TICKET_STATUS_OPTIONS, TICKET_PRIORITY_OPTIONS } from './ticket.model';

@Component({
  selector: 'app-dashboard',
  imports: [RouterLink],
  template: `
    <div class="dashboard">
      <h2>Dashboard</h2>

      <div class="stats">
        <div class="stat-card">
          <div class="value">{{ totalTickets() }}</div>
          <div class="label">Total Tickets</div>
        </div>
        <div class="stat-card">
          <div class="value">{{ openTickets() }}</div>
          <div class="label">Open</div>
        </div>
        <div class="stat-card">
          <div class="value">{{ inProgressTickets() }}</div>
          <div class="label">In Progress</div>
        </div>
        <div class="stat-card">
          <div class="value">{{ resolvedTickets() }}</div>
          <div class="label">Resolved</div>
        </div>
      </div>

      <div class="sections">
        <div class="section">
          <h3>By Status</h3>
          @for (status of TICKET_STATUS_OPTIONS; track status) {
            <div class="bar-row">
              <span class="bar-label">{{ status }}</span>
              <div class="bar-bg">
                <div class="bar-fill" [style.width.%]="statusPercentage(status)"></div>
              </div>
              <span class="bar-value">{{ statusCount(status) }}</span>
            </div>
          }
        </div>

        <div class="section">
          <h3>By Priority</h3>
          @for (priority of TICKET_PRIORITY_OPTIONS; track priority) {
            <div class="bar-row">
              <span class="bar-label">{{ priority }}</span>
              <div class="bar-bg">
                <div class="bar-fill priority-{{ priority }}" [style.width.%]="priorityPercentage(priority)"></div>
              </div>
              <span class="bar-value">{{ priorityCount(priority) }}</span>
            </div>
          }
        </div>
      </div>

      <a routerLink="/tickets/new" class="btn">Create New Ticket</a>
    </div>
  `,
  styles: [`
    .dashboard { }
    h2 { margin-bottom: 1rem; }
    .stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
    .stat-card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .stat-card .value { font-size: 2rem; font-weight: bold; color: #1976d2; }
    .stat-card .label { color: #666; margin-top: 0.25rem; }
    .sections { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem; }
    .section { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .section h3 { margin-bottom: 0.75rem; }
    .bar-row { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; }
    .bar-label { flex: 0 0 80px; font-size: 0.85rem; text-transform: capitalize; }
    .bar-bg { flex: 1; height: 20px; background: #e0e0e0; border-radius: 10px; overflow: hidden; }
    .bar-fill { height: 100%; background: #1976d2; border-radius: 10px; transition: width 0.3s; }
    .bar-fill.priority-critical { background: #d32f2f; }
    .bar-fill.priority-high { background: #f57c00; }
    .bar-fill.priority-medium { background: #fbc02d; }
    .bar-fill.priority-low { background: #388e3c; }
    .bar-value { flex: 0 0 30px; text-align: right; font-weight: bold; }
    .btn { display: inline-block; padding: 0.75rem 1.5rem; background: #1976d2; color: white; border-radius: 4px; text-decoration: none; }
    .btn:hover { background: #1565c0; text-decoration: none; }
  `]
})
export class DashboardComponent {
  readonly TICKET_STATUS_OPTIONS = TICKET_STATUS_OPTIONS;
  readonly TICKET_PRIORITY_OPTIONS = TICKET_PRIORITY_OPTIONS;

  private tickets = signal<Ticket[]>(MOCK_TICKETS);

  totalTickets = computed(() => this.tickets().length);
  openTickets = computed(() => this.tickets().filter(t => t.status === 'open').length);
  inProgressTickets = computed(() => this.tickets().filter(t => t.status === 'in-progress').length);
  resolvedTickets = computed(() => this.tickets().filter(t => t.status === 'resolved').length);

  statusCount = (status: string) => this.tickets().filter(t => t.status === status).length;
  statusPercentage = (status: string) =>
    this.totalTickets() > 0 ? (this.statusCount(status) / this.totalTickets()) * 100 : 0;

  priorityCount = (priority: string) => this.tickets().filter(t => t.priority === priority).length;
  priorityPercentage = (priority: string) =>
    this.totalTickets() > 0 ? (this.priorityCount(priority) / this.totalTickets()) * 100 : 0;
}

const MOCK_TICKETS: Ticket[] = [
  { id: 1, title: 'Login page broken', description: 'Users cannot log in on mobile Safari', status: 'open', priority: 'critical', assignee: 'Alice', createdAt: '2026-06-10', updatedAt: '2026-06-10' },
  { id: 2, title: 'Add dark mode', description: 'Implement dark mode toggle', status: 'in-progress', priority: 'medium', assignee: 'Bob', createdAt: '2026-06-09', updatedAt: '2026-06-11' },
  { id: 3, title: 'Update dependencies', description: 'Bump Angular to v21', status: 'open', priority: 'low', assignee: 'Alice', createdAt: '2026-06-08', updatedAt: '2026-06-08' },
  { id: 4, title: 'API rate limiting', description: 'Add rate limiting to public endpoints', status: 'resolved', priority: 'high', assignee: 'Bob', createdAt: '2026-06-07', updatedAt: '2026-06-12' },
  { id: 5, title: 'Performance regression', description: 'Dashboard loads 3s slower than baseline', status: 'in-progress', priority: 'high', assignee: 'Charlie', createdAt: '2026-06-06', updatedAt: '2026-06-11' },
  { id: 6, title: 'Write unit tests', description: 'Coverage for ticket module', status: 'open', priority: 'medium', assignee: 'Charlie', createdAt: '2026-06-05', updatedAt: '2026-06-05' }
];
