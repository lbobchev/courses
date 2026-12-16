import { Component } from '@angular/core';
import { ProductListComponent } from './product-list.component';

@Component({
  selector: 'app-root',
  imports: [ProductListComponent],
  template: `
    <h1>Dependency Injection Demo</h1>
    <app-product-list />
  `
})
export class AppComponent {}
