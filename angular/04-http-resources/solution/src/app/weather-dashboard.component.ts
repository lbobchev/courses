import { Component, inject, signal, computed, resource } from '@angular/core';
import { WeatherService } from './weather.service';
import { DatePipe } from '@angular/common';
import { firstValueFrom } from 'rxjs';

@Component({
  selector: 'app-weather-dashboard',
  imports: [DatePipe],
  template: `
    <div class="controls">
      <label for="city-select">City:</label>
      <select id="city-select" (change)="selectCity($event)">
        @for (city of cities; track city.name) {
          <option [value]="city.name" [selected]="city.name === selectedCity()">{{ city.name }}</option>
        }
      </select>
      <button (click)="refresh()" [disabled]="weatherResource.isLoading()">Refresh</button>
    </div>

    <h2>7-Day Forecast for {{ selectedCity() }}</h2>

    @if (weatherResource.isLoading()) {
      <div class="loading">
        <div class="spinner"></div>
        <p>Loading forecast...</p>
      </div>
    } @else if (weatherResource.error()) {
      <div class="error">
        <p>Failed to load weather data.</p>
        <p class="error-detail">{{ weatherResource.error() }}</p>
        <button (click)="refresh()">Retry</button>
      </div>
    } @else if (forecasts().length > 0) {
      <div class="forecast">
        @for (day of forecasts(); track day.date) {
          <div class="card">
            <p class="date">{{ day.date | date:'EEE, MMM d' }}</p>
            <p class="temp">{{ day.temperatureC }}°C / {{ day.temperatureF }}°F</p>
            <p class="summary">{{ day.summary }}</p>
          </div>
        }
      </div>
    } @else {
      <div class="loading">
        <p>No forecast data available.</p>
      </div>
    }
  `,
  styles: [`
    .controls { display: flex; gap: 0.5rem; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; }
    select { padding: 0.5rem; border: 1px solid #ddd; border-radius: 4px; }
    button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #1976d2; color: white; }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    .loading { text-align: center; padding: 2rem; color: #666; }
    .spinner { border: 3px solid #e0e0e0; border-top: 3px solid #1976d2; border-radius: 50%; width: 40px; height: 40px; animation: spin 0.8s linear infinite; margin: 0 auto 1rem; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .error { text-align: center; padding: 2rem; color: #d32f2f; }
    .error-detail { font-size: 0.85rem; color: #999; margin: 0.5rem 0; }
    .error button { background: #d32f2f; margin-top: 0.5rem; }
    .forecast { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 1rem; }
    .card { background: white; border-radius: 8px; padding: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .card .date { font-weight: bold; color: #1976d2; }
    .card .temp { font-size: 1.5rem; margin: 0.5rem 0; }
    .card .summary { color: #666; }
  `]
})
export class WeatherDashboardComponent {
  private weatherService = inject(WeatherService);

  cities = [
    { name: 'London', lat: 51.5, lon: -0.12 },
    { name: 'New York', lat: 40.71, lon: -74.01 },
    { name: 'Tokyo', lat: 35.68, lon: 139.69 },
    { name: 'Paris', lat: 48.86, lon: 2.35 },
    { name: 'Sydney', lat: -33.87, lon: 151.21 }
  ];

  selectedCity = signal(this.cities[0].name);

  private selectedLatLon = computed(() => {
    const city = this.cities.find(c => c.name === this.selectedCity());
    return city ?? this.cities[0];
  });

  weatherResource = resource({
    params: () => this.selectedLatLon(),
    loader: ({ params: { lat, lon } }) =>
      firstValueFrom(this.weatherService.getForecast(lat, lon))
  });

  forecasts = computed(() => this.weatherResource.value() ?? []);

  selectCity(event: Event): void {
    const select = event.target as HTMLSelectElement;
    this.selectedCity.set(select.value);
  }

  refresh(): void {
    this.weatherResource.reload();
  }
}
