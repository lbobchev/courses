import { Component, input, output } from '@angular/core';
import { Product } from './product.model';

@Component({
  selector: 'app-product-card',
  template: `
    <div class="card">
      <h3>{{ product().name }}</h3>
      <p class="price">\${{ product().price }}</p>
      <button (click)="addToCartClick()">Add to Cart</button>
    </div>
  `,
  styles: [`
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin: 0.5rem; background: white; display: flex; justify-content: space-between; align-items: center; }
    h3 { margin: 0; }
    .price { color: #2e7d32; font-weight: bold; }
    button { background: #1976d2; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; }
  `]
})
export class ProductCardComponent {
  product = input.required<Product>();
  addToCart = output<Product>();

  addToCartClick(): void {
    this.addToCart.emit(this.product());
  }
}
