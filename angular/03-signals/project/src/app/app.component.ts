import { Component } from '@angular/core';
import { CounterComponent } from './counter.component';
import { StatsComponent } from './stats.component';

@Component({
  selector: 'app-root',
  imports: [CounterComponent, StatsComponent],
  template: `
    <h1>Signals Demo</h1>
    <app-counter />
    <app-stats />
  `
})
export class AppComponent {}
