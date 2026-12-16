import { Component } from '@angular/core';
import { WeatherDashboardComponent } from './weather-dashboard.component';

@Component({
  selector: 'app-root',
  imports: [WeatherDashboardComponent],
  template: `
    <h1>Weather Dashboard</h1>
    <app-weather-dashboard />
  `
})
export class AppComponent {}
