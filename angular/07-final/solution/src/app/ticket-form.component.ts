import { Component, computed, inject, input } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { ReactiveFormsModule, FormControl, FormGroup, Validators } from '@angular/forms';
import { Ticket, TICKET_PRIORITY_OPTIONS } from './ticket.model';

@Component({
  selector: 'app-ticket-form',
  imports: [ReactiveFormsModule, RouterLink],
  template: `
    <h2>{{ isEditing() ? 'Edit Ticket' : 'Create Ticket' }}</h2>

    <form [formGroup]="ticketForm" (ngSubmit)="onSubmit()">
      <div class="form-group">
        <label for="title">Title</label>
        <input id="title" type="text" formControlName="title" placeholder="Ticket title" />
        @if (titleCtrl.invalid && titleCtrl.touched) {
          <p class="error">Title is required.</p>
        }
      </div>

      <div class="form-group">
        <label for="description">Description</label>
        <textarea id="description" formControlName="description" placeholder="Describe the issue..."></textarea>
      </div>

      <div class="form-group">
        <label for="priority">Priority</label>
        <select id="priority" formControlName="priority">
          @for (p of priorityOptions; track p) {
            <option [value]="p">{{ p }}</option>
          }
        </select>
      </div>

      <div class="form-group">
        <label for="assignee">Assignee</label>
        <input id="assignee" type="text" formControlName="assignee" placeholder="Assignee name" />
      </div>

      <div class="actions">
        <button type="submit" [disabled]="ticketForm.invalid">
          {{ isEditing() ? 'Update Ticket' : 'Create Ticket' }}
        </button>
        <a routerLink="/tickets" class="cancel">Cancel</a>
      </div>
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
    button[type="submit"] { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; }
    button[type="submit"]:disabled { background: #ccc; cursor: not-allowed; }
    .cancel { padding: 0.5rem 1rem; border-radius: 4px; background: #f5f5f5; color: #333; text-decoration: none; }
  `]
})
export class TicketFormComponent {
  readonly priorityOptions = TICKET_PRIORITY_OPTIONS;

  id = input<string | undefined>(undefined, { alias: 'id' });
  isEditing = computed(() => this.id() !== undefined);

  private router = inject(Router);

  ticketForm = new FormGroup({
    title: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    description: new FormControl('', { nonNullable: true }),
    priority: new FormControl<'low' | 'medium' | 'high' | 'critical'>('medium', { nonNullable: true }),
    assignee: new FormControl('', { nonNullable: true })
  });

  get titleCtrl() { return this.ticketForm.controls.title; }

  onSubmit(): void {
    if (this.ticketForm.valid) {
      const data = this.ticketForm.getRawValue();
      console.log('Ticket submitted:', data);
      this.router.navigate(['/tickets']);
    }
  }
}
