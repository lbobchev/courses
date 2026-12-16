import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { WeatherForecast, OpenMeteoResponse, WEATHER_CODES } from './weather.model';
import { map } from 'rxjs/operators';
import { of } from 'rxjs';
import { catchError } from 'rxjs/operators';

@Injectable({ providedIn: 'root' })
export class WeatherService {
  private http = inject(HttpClient);

  private baseUrl = 'https://api.open-meteo.com/v1/forecast';

  getForecast(latitude: number, longitude: number) {
    const url = `${this.baseUrl}?latitude=${latitude}&longitude=${longitude}&daily=temperature_2m_max,temperature_2m_min,weathercode&timezone=auto&forecast_days=7`;
    return this.http.get<OpenMeteoResponse>(url).pipe(
      map(response => this.mapResponse(response)),
      catchError(err => {
        console.error('Weather API error:', err);
        return of([] as WeatherForecast[]);
      })
    );
  }

  private mapResponse(data: OpenMeteoResponse): WeatherForecast[] {
    return data.daily.time.map((date, i) => ({
      date,
      temperatureC: data.daily.temperature_2m_max[i],
      temperatureF: Math.round(data.daily.temperature_2m_max[i] * 9 / 5 + 32),
      summary: WEATHER_CODES[data.daily.weathercode[i]] ?? 'Unknown'
    }));
  }
}
