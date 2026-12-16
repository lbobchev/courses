import { Component, inject, OnInit } from '@angular/core';
import { ProductCardComponent } from './product-card.component';
import { Product } from './product.model';
import { LoggerService } from './logger.service';
import { ConfigService } from './config.service';
import { CartService } from './cart.service';

@Component({
  selector: 'app-product-list',
  imports: [ProductCardComponent],
  template: `
    <div class="config-info">
      <small>App v{{ config.appVersion }} — API: {{ config.apiUrl }}</small>
    </div>

    <h2>Products</h2>

    @for (product of products; track product.id) {
      <app-product-card
        [product]="product"
        (addToCart)="addToCart($event)"
      />
    }

    <div class="cart-summary">
      <p>Cart items: {{ cart.count() }}</p>
      @if (cart.items().length > 0) {
        <ul>
          @for (item of cart.items(); track item.id) {
            <li>
              {{ item.name }} — \${{ item.price }}
              <button (click)="cart.removeItem(item.id)">Remove</button>
            </li>
          }
        </ul>
        <button (click)="cart.clear()">Clear Cart</button>
      }
    </div>
  `,
  styles: [`
    .config-info { margin-bottom: 1rem; color: #666; }
    .cart-summary { margin-top: 2rem; padding: 1rem; background: #e8f5e9; border-radius: 8px; }
    .cart-summary ul { list-style: none; padding: 0; }
    .cart-summary li { padding: 0.25rem 0; display: flex; gap: 0.5rem; align-items: center; }
    .cart-summary button { background: #d32f2f; color: white; border: none; padding: 0.25rem 0.5rem; border-radius: 4px; cursor: pointer; font-size: 0.8rem; }
  `]
})
export class ProductListComponent implements OnInit {
  private logger = inject(LoggerService);
  private cartService = inject(CartService);
  config = inject(ConfigService);
  cart = this.cartService;

  products: Product[] = [
    { id: 1, name: 'Laptop', price: 999 },
    { id: 2, name: 'Mouse', price: 25 },
    { id: 3, name: 'Keyboard', price: 75 }
  ];

  ngOnInit(): void {
    this.logger.log('ProductListComponent initialized');
    this.logger.log(`Config loaded: ${JSON.stringify(this.config.getConfig())}`);
  }

  addToCart(product: Product): void {
    this.logger.log(`Adding to cart: ${product.name} ($${product.price})`);
    this.cartService.addItem(product);
  }
}
