import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { WeatherForecast } from './weather.model';

// TODO: Add @Injectable decorator
export class WeatherService {
  private http = inject(HttpClient);

  private apiUrl = 'https://api.open-meteo.com/v1/forecast';

  // TODO: Implement getForecast() method using HttpClient
  // TODO: Add error handling with catchError
  // TODO: Add retry logic with retry(2)

  // TODO: Use resource() or httpResource() for declarative data loading
}
