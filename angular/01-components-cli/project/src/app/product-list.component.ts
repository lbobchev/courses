import { Component } from '@angular/core';
import { Product } from './product.model';
import { ProductCardComponent } from './product-card.component';

@Component({
  selector: 'app-product-list',
  imports: [ProductCardComponent],
  template: `
    <h2>Products</h2>
    <!-- TODO: Use @for to iterate over products and render ProductCardComponent -->
    <!-- TODO: Add @empty block when no products -->

    <!-- TODO: Display total count using a computed signal -->
  `
})
export class ProductListComponent {
  // TODO: Create a signal containing an array of sample products

  // TODO: Create a computed signal for the total count

  // TODO: Handle addToCart event from child component
}
