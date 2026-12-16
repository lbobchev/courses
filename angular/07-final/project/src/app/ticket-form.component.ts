import { Component, signal } from '@angular/core';
import { ReactiveFormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-ticket-form',
  imports: [ReactiveFormsModule, RouterLink],
  template: `
    <h2>{{ isEditing() ? 'Edit Ticket' : 'Create Ticket' }}</h2>

    <form (ngSubmit)="onSubmit()">
      <!-- TODO: Add form fields -->
      <!-- - Title (required) -->
      <!-- - Description (textarea) -->
      <!-- - Priority (select) -->
      <!-- - Assignee (select or input) -->

      <!-- TODO: Show validation errors -->

      <!-- TODO: Add submit button (disabled when invalid) -->
      <!-- TODO: Add cancel button -->
    </form>
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    form { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); max-width: 600px; }
    .form-group { margin-bottom: 1rem; }
    label { display: block; margin-bottom: 0.25rem; font-weight: 500; }
    input, textarea, select { width: 100%; padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px; font-size: 1rem; }
    textarea { min-height: 100px; resize: vertical; }
    .error { color: #d32f2f; font-size: 0.85rem; margin-top: 0.25rem; }
    .actions { display: flex; gap: 0.5rem; margin-top: 1rem; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; }
    button[type="submit"] { background: #1976d2; color: white; }
    button[type="submit"]:disabled { background: #ccc; cursor: not-allowed; }
    .cancel { background: #f5f5f5; }
  `]
})
export class TicketFormComponent {
  // TODO: Check if editing (has :id param) or creating
  readonly isEditing = signal(false);
  // TODO: Create FormGroup with controls and validators
  // TODO: Implement onSubmit() that calls service
  onSubmit(): void {}
  // TODO: On edit, load existing ticket data and patch form
  // TODO: Navigate back on success
}
