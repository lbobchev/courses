import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Product } from './product.model';
import { LazyHeavyComponent } from './lazy-heavy.component';

@Component({
  selector: 'app-product-list',
  imports: [RouterLink, LazyHeavyComponent],
  template: `
    <h2>Product Catalog</h2>

    <div class="filters">
      <button (click)="selectedCategory.set(null)" [class.active]="!selectedCategory()">All</button>
      @for (cat of categories(); track cat) {
        <button (click)="selectedCategory.set(cat)" [class.active]="selectedCategory() === cat">{{ cat }}</button>
      }
    </div>

    <div class="products">
      @for (product of filteredProducts(); track product.id) {
        <div class="card">
          <h3>{{ product.name }}</h3>
          <p class="price">\${{ product.price }}</p>
          <div class="stars">@for (_ of [].constructor(5); track $index) { @if ($index < product.rating) { ★ } @else { ☆ } }</div>
          <a [routerLink]="['/products', product.id]">View Details →</a>
          @if (!product.inStock) {
            <span class="badge">Out of Stock</span>
          }
        </div>
      } @empty {
        <p class="empty">No products found in this category.</p>
      }
    </div>

    @defer (on viewport) {
      <app-lazy-heavy />
    } @placeholder {
      <p class="hint">Scroll down for analytics...</p>
    }
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .filters { display: flex; gap: 0.5rem; margin-bottom: 1rem; flex-wrap: wrap; }
    .filters button { padding: 0.35rem 0.75rem; border: 1px solid #1976d2; border-radius: 16px; cursor: pointer; background: white; color: #1976d2; }
    .filters button.active { background: #1976d2; color: white; }
    .products { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
    .card { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); position: relative; }
    .card h3 { margin: 0 0 0.25rem; }
    .price { color: #2e7d32; font-weight: bold; font-size: 1.1rem; }
    .stars { color: #f59e0b; margin: 0.25rem 0; }
    .card a { display: inline-block; margin-top: 0.5rem; color: #1976d2; text-decoration: none; }
    .card a:hover { text-decoration: underline; }
    .badge { position: absolute; top: 0.5rem; right: 0.5rem; background: #d32f2f; color: white; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem; }
    .empty { grid-column: 1 / -1; text-align: center; color: #999; padding: 2rem; }
    .hint { text-align: center; color: #999; padding: 2rem; }
  `]
})
export class ProductListComponent {
  allProducts: Product[] = [
    { id: 1, name: 'Laptop', price: 999, description: 'High-performance laptop', category: 'Electronics', rating: 4, inStock: true },
    { id: 2, name: 'Mouse', price: 25, description: 'Wireless mouse', category: 'Electronics', rating: 3, inStock: true },
    { id: 3, name: 'Desk Chair', price: 299, description: 'Ergonomic chair', category: 'Furniture', rating: 5, inStock: true },
    { id: 4, name: 'Notebook', price: 5, description: 'Lined notebook', category: 'Stationery', rating: 2, inStock: true },
    { id: 5, name: 'Monitor', price: 349, description: '4K monitor', category: 'Electronics', rating: 4, inStock: false },
    { id: 6, name: 'Desk Lamp', price: 45, description: 'LED desk lamp', category: 'Furniture', rating: 3, inStock: true }
  ];

  products = signal(this.allProducts);
  selectedCategory = signal<string | null>(null);

  categories = computed(() => [...new Set(this.allProducts.map(p => p.category))]);

  filteredProducts = computed(() => {
    const cat = this.selectedCategory();
    return cat ? this.products().filter(p => p.category === cat) : this.products();
  });
}
