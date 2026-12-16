import { Component, computed, signal } from '@angular/core';
import { Product } from './product.model';
import { ProductCardComponent } from './product-card.component';

@Component({
  selector: 'app-product-list',
  imports: [ProductCardComponent],
  template: `
    <h2>Products</h2>

    @for (product of products(); track product.id) {
      <app-product-card
        [product]="product"
        (addToCart)="onAddToCart($event)"
      />
    } @empty {
      <p>No products available.</p>
    }

    <p class="count">Total products: {{ totalCount() }}</p>

    @if (cartItems().length > 0) {
      <div class="cart-summary">
        <h3>Cart ({{ cartItems().length }})</h3>
        <ul>
          @for (item of cartItems(); track item.id) {
            <li>{{ item.name }} — \${{ item.price }}</li>
          }
        </ul>
      </div>
    }
  `,
  styles: [`
    .count { margin-top: 1rem; font-weight: bold; text-align: center; }
    .cart-summary { margin-top: 2rem; padding: 1rem; background: #e8f5e9; border-radius: 8px; }
    .cart-summary ul { list-style: none; padding: 0; }
    .cart-summary li { padding: 0.25rem 0; }
  `]
})
export class ProductListComponent {
  products = signal<Product[]>([
    { id: 1, name: 'Laptop', price: 999, description: 'High-performance laptop for work and play.', imageUrl: 'https://picsum.photos/seed/laptop/300/200' },
    { id: 2, name: 'Mouse', price: 25, description: 'Wireless ergonomic mouse.', imageUrl: 'https://picsum.photos/seed/mouse/300/200' },
    { id: 3, name: 'Keyboard', price: 75, description: 'Mechanical keyboard with RGB lighting.', imageUrl: 'https://picsum.photos/seed/keyboard/300/200' },
    { id: 4, name: 'Monitor', price: 349, description: '27-inch 4K UHD monitor.', imageUrl: 'https://picsum.photos/seed/monitor/300/200' }
  ]);

  totalCount = computed(() => this.products().length);

  cartItems = signal<Product[]>([]);

  onAddToCart(product: Product): void {
    this.cartItems.update(items => [...items, product]);
  }
}
