import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Product } from './product.model';

@Component({
  selector: 'app-product-detail',
  imports: [RouterLink],
  template: `
    <button (click)="goBack()">← Back to Products</button>

    <!-- TODO: Use @if to show loading state -->
    <!-- TODO: Use @switch to show different views based on product status -->
    <!-- TODO: Show product details -->
    <!-- TODO: Add "Add to Cart" button -->
  `,
  styles: [`
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #f5f5f5; margin-bottom: 1rem; }
    .detail { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
  `]
})
export class ProductDetailComponent {
  // TODO: Use input.required() to get the route param ':id'
  // TODO: Find product by id from a product list

  goBack(): void {
    // TODO: Navigate to /products with the Router
  }
}
