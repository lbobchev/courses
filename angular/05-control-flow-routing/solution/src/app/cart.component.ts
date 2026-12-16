import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Product } from './product.model';

@Component({
  selector: 'app-cart',
  imports: [RouterLink],
  template: `
    <h2>Shopping Cart</h2>

    @if (cartItems().length > 0) {
      <div class="items">
        @for (item of cartItems(); track item.id) {
          <div class="item">
            <div>
              <strong>{{ item.name }}</strong>
              <p class="price">\${{ item.price }}</p>
            </div>
            <button class="remove" (click)="removeItem(item.id)">Remove</button>
          </div>
        }
      </div>

      <div class="total">
        <p>Total: <span>\${{ totalPrice() }}</span></p>
        <button class="checkout" (click)="checkout()">Proceed to Checkout</button>
      </div>
    } @else {
      <div class="empty">
        <p>Your cart is empty.</p>
        <a routerLink="/products">Continue Shopping</a>
      </div>
    }
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .items { display: flex; flex-direction: column; gap: 0.5rem; }
    .item { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; background: white; border-radius: 8px; }
    .price { color: #2e7d32; font-weight: bold; margin-top: 0.25rem; }
    .remove { padding: 0.35rem 0.75rem; border: none; border-radius: 4px; cursor: pointer; background: #d32f2f; color: white; font-size: 0.8rem; }
    .total { margin-top: 1rem; text-align: right; }
    .total p { font-size: 1.2rem; }
    .total span { color: #2e7d32; font-weight: bold; }
    .checkout { margin-top: 0.5rem; padding: 0.75rem 2rem; border: none; border-radius: 4px; cursor: pointer; background: #2e7d32; color: white; font-size: 1rem; }
    .empty { text-align: center; padding: 2rem; color: #999; }
    .empty a { display: inline-block; margin-top: 1rem; color: #1976d2; text-decoration: none; }
  `]
})
export class CartComponent {
  cartItems = signal<Product[]>([]);

  totalPrice = computed(() =>
    this.cartItems().reduce((sum, item) => sum + item.price, 0)
  );

  removeItem(id: number): void {
    this.cartItems.update(items => items.filter(i => i.id !== id));
  }

  checkout(): void {
    alert(`Checkout total: $${this.totalPrice()}`);
  }
}
