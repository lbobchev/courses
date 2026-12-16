import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-cart',
  imports: [RouterLink],
  template: `
    <h2>Shopping Cart</h2>

    <!-- TODO: Use @for with track to show cart items -->

    <!-- TODO: Use @empty when cart is empty -->

    <!-- TODO: Show total price with @if -->

    <!-- TODO: Add checkout button (disabled when empty) -->

    <a routerLink="/products">Continue Shopping</a>
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .item { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; background: white; border-radius: 8px; margin-bottom: 0.5rem; }
    .empty { text-align: center; padding: 2rem; color: #999; }
    .total { margin-top: 1rem; text-align: right; font-size: 1.2rem; font-weight: bold; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    .checkout { background: #2e7d32; color: white; margin-top: 0.5rem; }
    .remove { background: #d32f2f; color: white; font-size: 0.8rem; }
    a { display: inline-block; margin-top: 1rem; color: #1976d2; }
  `]
})
export class CartComponent {
  // TODO: Create/reference a cart service or signal
  // TODO: Compute total price
  // TODO: Add remove item method
  // TODO: Add checkout method
}
