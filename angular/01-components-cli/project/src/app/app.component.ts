import { Component } from '@angular/core';
import { ProductListComponent } from './product-list.component';

@Component({
  selector: 'app-root',
  imports: [ProductListComponent],
  template: `
    <h1>Product Store</h1>
    <!-- TODO: Add ProductListComponent here -->
  `
})
export class AppComponent {}
