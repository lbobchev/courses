import { Component, input, output } from '@angular/core';
import { Product } from './product.model';

@Component({
  selector: 'app-product-card',
  template: `
    <div class="card">
      <img [src]="product().imageUrl" [alt]="product().name" />
      <h3>{{ product().name }}</h3>
      <p class="price">\${{ product().price }}</p>
      <p class="description">{{ product().description }}</p>
      <button (click)="addToCartClick()">Add to Cart</button>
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
  product = input.required<Product>();
  addToCart = output<Product>();

  addToCartClick(): void {
    this.addToCart.emit(this.product());
  }
}
