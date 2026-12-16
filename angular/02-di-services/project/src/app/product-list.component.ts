import { Component } from '@angular/core';
import { ProductCardComponent } from './product-card.component';
import { Product } from './product.model';

// TODO: Import LoggerService, ConfigService, CartService

@Component({
  selector: 'app-product-list',
  imports: [ProductCardComponent],
  template: `
    <h2>Products</h2>
    <!-- TODO: Display config info -->
    <!-- TODO: Display cart count from CartService -->
    <!-- TODO: Render product cards -->
  `
})
export class ProductListComponent {
  // TODO: Inject LoggerService, ConfigService, CartService using inject()

  products: Product[] = [
    { id: 1, name: 'Laptop', price: 999 },
    { id: 2, name: 'Mouse', price: 25 },
    { id: 3, name: 'Keyboard', price: 75 }
  ];

  ngOnInit() {
    // TODO: Log that component initialized
    // TODO: Log current config values
  }

  addToCart(product: Product) {
    // TODO: Log the add to cart action
    // TODO: Use CartService to add the product
  }
}
