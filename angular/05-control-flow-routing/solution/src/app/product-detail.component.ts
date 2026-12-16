import { Component, computed, input, inject } from '@angular/core';
import { Router } from '@angular/router';
import { Product } from './product.model';

@Component({
  selector: 'app-product-detail',
  template: `
    <button class="back-btn" (click)="goBack()">← Back to Products</button>

    @if (product(); as p) {
      @switch (p.rating) {
        @case (5) { <div class="top-rated">★ Top Rated</div> }
        @case (4) { <div class="good">★ Highly Rated</div> }
        @default { }
      }

      <div class="detail">
        <h2>{{ p.name }}</h2>
        <p class="price">\${{ p.price }}</p>
        <div class="stars">@for (_ of [].constructor(5); track $index) { @if ($index < p.rating) { ★ } @else { ☆ } }</div>
        <p class="description">{{ p.description }}</p>
        <p class="category">Category: <strong>{{ p.category }}</strong></p>

        @if (p.inStock) {
          <p class="in-stock">✓ In Stock</p>
          <button class="add-btn">Add to Cart</button>
        } @else {
          <p class="out-of-stock">✗ Out of Stock</p>
          <button class="add-btn" disabled>Out of Stock</button>
        }
      </div>
    } @else {
      <p class="not-found">Product not found.</p>
    }
  `,
  styles: [`
    .back-btn { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #f5f5f5; margin-bottom: 1rem; }
    .back-btn:hover { background: #e0e0e0; }
    .top-rated { background: #f59e0b; color: white; padding: 0.25rem 0.75rem; border-radius: 4px; display: inline-block; margin-bottom: 0.5rem; }
    .good { background: #e3f2fd; color: #1976d2; padding: 0.25rem 0.75rem; border-radius: 4px; display: inline-block; margin-bottom: 0.5rem; }
    .detail { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .price { font-size: 1.5rem; color: #2e7d32; font-weight: bold; }
    .stars { color: #f59e0b; margin: 0.5rem 0; }
    .description { margin: 0.5rem 0; line-height: 1.6; }
    .in-stock { color: #2e7d32; font-weight: bold; }
    .out-of-stock { color: #d32f2f; font-weight: bold; }
    .add-btn { margin-top: 1rem; padding: 0.75rem 1.5rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; font-size: 1rem; }
    .add-btn:disabled { background: #ccc; cursor: not-allowed; }
    .not-found { text-align: center; padding: 2rem; color: #999; }
  `]
})
export class ProductDetailComponent {
  id = input.required<number>({ alias: 'id' });
  private router = inject(Router);

  private allProducts: Product[] = [
    { id: 1, name: 'Laptop', price: 999, description: 'High-performance laptop with 16GB RAM and 512GB SSD.', category: 'Electronics', rating: 4, inStock: true },
    { id: 2, name: 'Mouse', price: 25, description: 'Wireless ergonomic mouse with long battery life.', category: 'Electronics', rating: 3, inStock: true },
    { id: 3, name: 'Desk Chair', price: 299, description: 'Ergonomic mesh back chair with lumbar support.', category: 'Furniture', rating: 5, inStock: true },
    { id: 4, name: 'Notebook', price: 5, description: 'Premium lined notebook, 200 pages.', category: 'Stationery', rating: 2, inStock: true },
    { id: 5, name: 'Monitor', price: 349, description: '27-inch 4K UHD monitor with HDR support.', category: 'Electronics', rating: 4, inStock: false },
    { id: 6, name: 'Desk Lamp', price: 45, description: 'LED desk lamp with adjustable brightness.', category: 'Furniture', rating: 3, inStock: true }
  ];

  product = computed(() => this.allProducts.find(p => p.id === Number(this.id())) ?? null);

  goBack(): void {
    this.router.navigate(['/products']);
  }
}
