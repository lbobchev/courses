import { Component, computed, effect, signal } from '@angular/core';

@Component({
  selector: 'app-counter',
  template: `
    <h2>Counter</h2>
    <p>Count: <strong>{{ count() }}</strong></p>

    <div class="buttons">
      <button (click)="increment()">+ Increment</button>
      <button (click)="decrement()">- Decrement</button>
      <button (click)="reset()">↺ Reset</button>
      <button (click)="setAmount(10)">Set to 10</button>
    </div>

    <div class="stats">
      <p>Doubled: {{ doubled() }}</p>
      <p>Squared: {{ squared() }}</p>
      <p>Is positive: {{ isPositive() ? '✓ Yes' : '✗ No' }}</p>
      <p>Even: {{ isEven() ? '✓ Yes' : '✗ No' }}</p>
    </div>
  `,
  styles: [`
    h2 { margin: 1rem 0 0.5rem; }
    p { margin: 0.25rem 0; }
    .buttons { display: flex; gap: 0.5rem; margin: 0.5rem 0; flex-wrap: wrap; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; font-size: 0.9rem; }
    button:hover { background: #1565c0; }
    .stats { margin-top: 0.5rem; padding: 0.5rem; background: #e3f2fd; border-radius: 4px; }
    .stats p { color: #1565c0; }
  `]
})
export class CounterComponent {
  count = signal(0);

  doubled = computed(() => this.count() * 2);
  squared = computed(() => this.count() ** 2);
  isPositive = computed(() => this.count() > 0);
  isEven = computed(() => this.count() % 2 === 0);

  private logEffect = effect(() => {
    console.log(`[Counter] Count changed to: ${this.count()}`);
  });

  increment(): void {
    this.count.update(v => v + 1);
  }

  decrement(): void {
    this.count.update(v => v - 1);
  }

  reset(): void {
    this.count.set(0);
  }

  setAmount(value: number): void {
    this.count.set(value);
  }
}
