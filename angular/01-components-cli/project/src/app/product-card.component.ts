import { Component } from '@angular/core';
import { Product } from './product.model';

@Component({
  selector: 'app-product-card',
  template: `
    <div class="card">
      <!-- TODO: Display product image using [src] binding -->
      <!-- TODO: Display product name using interpolation -->
      <!-- TODO: Display product price -->
      <!-- TODO: Add "Add to Cart" button that emits addToCart event -->
      <p class="description"><!-- TODO: Show truncated description --></p>
    </div>
  `,
  styles: [`
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin: 0.5rem; background: white; }
    img { max-width: 100%; height: 150px; object-fit: cover; border-radius: 4px; }
    h3 { margin: 0.5rem 0; }
    .price { color: #2e7d32; font-weight: bold; font-size: 1.2rem; }
    .description { color: #666; font-size: 0.9rem; margin-top: 0.5rem; }
    button { background: #1976d2; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; margin-top: 0.5rem; }
    button:hover { background: #1565c0; }
  `]
})
export class ProductCardComponent {
  // TODO: Add @Input() product using signal-based input
  // TODO: Add @Output() addToCart using output()

  // TODO: Create an addToCartClick() method that emits the product
}
