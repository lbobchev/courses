import { Component } from '@angular/core';
import { WeatherService } from './weather.service';

@Component({
  selector: 'app-weather-dashboard',
  template: `
    <h2>Forecast</h2>

    <!-- TODO: Add city selector or input -->

    <!-- TODO: Show loading state -->
    <!-- TODO: Show error state -->
    <!-- TODO: Show weather data -->
    <!-- TODO: Add retry button on error -->
  `,
  styles: [`
    h2 { margin-bottom: 1rem; }
    .loading { text-align: center; padding: 2rem; color: #666; }
    .spinner { border: 3px solid #e0e0e0; border-top: 3px solid #1976d2; border-radius: 50%; width: 40px; height: 40px; animation: spin 0.8s linear infinite; margin: 0 auto 1rem; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .error { text-align: center; padding: 2rem; color: #d32f2f; }
    .error button { margin-top: 0.5rem; padding: 0.5rem 1rem; background: #d32f2f; color: white; border: none; border-radius: 4px; cursor: pointer; }
    .forecast { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1rem; }
    .card { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .card .date { font-weight: bold; color: #1976d2; }
    .card .temp { font-size: 1.5rem; margin: 0.5rem 0; }
    .card .summary { color: #666; }
  `]
})
export class WeatherDashboardComponent {
  // TODO: Inject WeatherService
  // TODO: Create resource or signal for weather data
  // TODO: Handle loading, error, and success states
  // TODO: Add method to retry on error
  // TODO: Add method to change city
}
