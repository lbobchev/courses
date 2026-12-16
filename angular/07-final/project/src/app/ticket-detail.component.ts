import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-ticket-detail',
  imports: [RouterLink],
  template: `
    <button (click)="goBack()">← Back to Tickets</button>

    <!-- TODO: Display ticket details -->
    <!-- - Title, description, status, priority, assignee -->
    <!-- - Created/updated dates -->

    <!-- TODO: Add action buttons (Edit, Change Status) -->

    <!-- TODO: Display comments section -->

    <!-- TODO: Handle loading/error states -->
  `,
  styles: [`
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #f5f5f5; margin-bottom: 1rem; }
    .detail { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
  `]
})
export class TicketDetailComponent {
  // TODO: Get ticket ID from route params using input()
  // TODO: Fetch ticket details using resource/httpResource
  // TODO: Implement goBack() using Router
  goBack(): void {}
  // TODO: Add status update functionality
}
