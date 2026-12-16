import { Component } from '@angular/core';
import { SearchComponent } from './search.component';

@Component({
  selector: 'app-root',
  imports: [SearchComponent],
  template: `
    <h1>RxJS & Signals Interop</h1>
    <app-search />
  `
})
export class AppComponent {}
