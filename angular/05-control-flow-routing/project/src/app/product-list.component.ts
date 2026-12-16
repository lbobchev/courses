import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Product } from './product.model';

@Component({
  selector: 'app-product-list',
  imports: [RouterLink],
  template: `
    <h2>Product Catalog</h2>

    <!-- TODO: Add category filter buttons using @for -->

    <!-- TODO: Display products with @for and track -->
    <!-- TODO: Add @empty block for no products -->

    <!-- TODO: Use @if to show/hide "out of stock" badge -->

    <!-- TODO: Use @defer to lazy load heavy analytics component -->

    <div class="products">
      @for (product of products(); track product.id) {
        <div class="card">
          <h3>{{ product.name }}</h3>
          <p class="price">\${{ product.price }}</p>
          <!-- TODO: Display rating with stars -->
          <!-- TODO: Add routerLink to product detail -->
          <a [routerLink]="['/products', product.id]">View Details →</a>
        </div>
      } @empty {
        <p class="empty">No products found.</p>
      }
    </div>
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .products { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
    .card { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .card h3 { margin: 0 0 0.25rem; }
    .price { color: #2e7d32; font-weight: bold; font-size: 1.1rem; }
    .empty { grid-column: 1 / -1; text-align: center; color: #999; padding: 2rem; }
  `]
})
export class ProductListComponent {
  // TODO: Create signal for products array
  readonly products = signal<Product[]>([]);
  // TODO: Create signal for selected category (or null for all)
  // TODO: Create computed signal for filtered products
  // TODO: Add category list computed signal
}
