import { Component, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { Ticket, TicketComment, TICKET_STATUS_OPTIONS } from './ticket.model';

@Component({
  selector: 'app-ticket-detail',
  imports: [RouterLink],
  template: `
    <button class="back-btn" (click)="goBack()">← Back to Tickets</button>

    @if (ticket(); as t) {
      <div class="detail">
        <div class="detail-header">
          <h2>{{ t.title }}</h2>
          <div class="badges">
            <span class="badge status-{{ t.status }}">{{ t.status }}</span>
            <span class="badge priority-{{ t.priority }}">{{ t.priority }}</span>
          </div>
        </div>

        <p class="description">{{ t.description }}</p>

        <div class="meta">
          <div><strong>Assignee:</strong> {{ t.assignee }}</div>
          <div><strong>Created:</strong> {{ t.createdAt }}</div>
          <div><strong>Updated:</strong> {{ t.updatedAt }}</div>
        </div>

        <div class="actions">
          <a [routerLink]="['/tickets', t.id, 'edit']" class="btn">Edit</a>
          <select (change)="updateStatus($event)" [value]="t.status">
            @for (s of TICKET_STATUS_OPTIONS; track s) {
              <option [value]="s">{{ s }}</option>
            }
          </select>
        </div>
      </div>

      <div class="comments-section">
        <h3>Comments</h3>
        @if (comments().length > 0) {
          @for (comment of comments(); track comment.id) {
            <div class="comment">
              <div class="comment-header">
                <strong>{{ comment.author }}</strong>
                <span class="comment-date">{{ comment.createdAt }}</span>
              </div>
              <p>{{ comment.content }}</p>
            </div>
          }
        } @else {
          <p class="no-comments">No comments yet.</p>
        }
      </div>
    } @else {
      <div class="loading">
        <p>Loading ticket...</p>
      </div>
    }
  `,
  styles: [`
    .back-btn { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #f5f5f5; margin-bottom: 1rem; }
    .back-btn:hover { background: #e0e0e0; }
    .detail { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 1rem; }
    .detail-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1rem; }
    .detail-header h2 { margin: 0; }
    .badges { display: flex; gap: 0.5rem; }
    .badge { padding: 0.2rem 0.6rem; border-radius: 12px; font-size: 0.8rem; font-weight: 600; text-transform: capitalize; }
    .status-open { background: #e3f2fd; color: #1565c0; }
    .status-in-progress { background: #fff3e0; color: #e65100; }
    .status-resolved { background: #e8f5e9; color: #2e7d32; }
    .status-closed { background: #f3e5f5; color: #7b1fa2; }
    .priority-critical { background: #ffebee; color: #c62828; }
    .priority-high { background: #fff3e0; color: #e65100; }
    .priority-medium { background: #fffde7; color: #f57f17; }
    .priority-low { background: #e8f5e9; color: #2e7d32; }
    .description { margin: 0.5rem 0; line-height: 1.6; color: #555; }
    .meta { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; margin: 1rem 0; padding: 1rem; background: #f9f9f9; border-radius: 4px; font-size: 0.9rem; }
    .actions { display: flex; gap: 0.5rem; align-items: center; }
    .btn { padding: 0.5rem 1rem; background: #1976d2; color: white; border-radius: 4px; text-decoration: none; }
    select { padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px; }
    .comments-section { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .comments-section h3 { margin-bottom: 1rem; }
    .comment { padding: 0.75rem; border-bottom: 1px solid #eee; }
    .comment:last-child { border-bottom: none; }
    .comment-header { display: flex; justify-content: space-between; margin-bottom: 0.25rem; font-size: 0.9rem; }
    .comment-date { color: #999; }
    .comment p { color: #555; }
    .no-comments { color: #999; text-align: center; padding: 1rem; }
    .loading { text-align: center; padding: 2rem; color: #999; }
  `]
})
export class TicketDetailComponent {
  readonly TICKET_STATUS_OPTIONS = TICKET_STATUS_OPTIONS;
  id = input.required<string>({ alias: 'id' });
  private router = inject(Router);

  private allTickets: Ticket[] = [
    { id: 1, title: 'Login page broken', description: 'Users cannot log in on mobile Safari', status: 'open', priority: 'critical', assignee: 'Alice', createdAt: '2026-06-10', updatedAt: '2026-06-10' },
    { id: 2, title: 'Add dark mode', description: 'Implement dark mode toggle for the dashboard', status: 'in-progress', priority: 'medium', assignee: 'Bob', createdAt: '2026-06-09', updatedAt: '2026-06-11' },
    { id: 3, title: 'Update dependencies', description: 'Bump Angular to v21 and migrate to new APIs', status: 'open', priority: 'low', assignee: 'Alice', createdAt: '2026-06-08', updatedAt: '2026-06-08' },
    { id: 4, title: 'API rate limiting', description: 'Add rate limiting to public API endpoints', status: 'resolved', priority: 'high', assignee: 'Bob', createdAt: '2026-06-07', updatedAt: '2026-06-12' },
    { id: 5, title: 'Performance regression', description: 'Dashboard loads 3s slower than baseline', status: 'in-progress', priority: 'high', assignee: 'Charlie', createdAt: '2026-06-06', updatedAt: '2026-06-11' },
    { id: 6, title: 'Write unit tests', description: 'Increase test coverage for ticket module', status: 'open', priority: 'medium', assignee: 'Charlie', createdAt: '2026-06-05', updatedAt: '2026-06-05' }
  ];

  ticket = computed(() => this.allTickets.find(t => t.id === Number(this.id())) ?? null);

  comments = signal<TicketComment[]>([]);

  goBack(): void {
    this.router.navigate(['/tickets']);
  }

  updateStatus(event: Event): void {
    const select = event.target as HTMLSelectElement;
    console.log(`Status changed to: ${select.value}`);
  }
}
