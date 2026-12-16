import { Component, signal } from '@angular/core';
import { SearchService } from './search.service';
import { RealtimeService } from './realtime.service';

@Component({
  selector: 'app-search',
  template: `
    <h2>Typeahead Search</h2>

    <div class="search-box">
      <input
        type="text"
        placeholder="Search..."
        #searchInput
      />
      @if (isSearching()) {
        <span class="spinner">Searching...</span>
      }
    </div>

    <!-- TODO: Display search results using @for -->

    <!-- TODO: Show loading indicator when searching -->

    <!-- TODO: Show real-time messages section -->

    <div class="results">
      @if (results().length > 0) {
        <ul>
          @for (item of results(); track item) {
            <li>{{ item }}</li>
          }
        </ul>
      } @else if (!isSearching()) {
        <p class="hint">Start typing to search...</p>
      }
    </div>

    <div class="realtime">
      <!-- TODO: Display real-time WebSocket messages -->
    </div>
  `,
  styles: [`
    h2 { margin-bottom: 0.5rem; }
    .search-box { display: flex; gap: 0.5rem; align-items: center; margin-bottom: 1rem; }
    input { padding: 0.75rem; border: 2px solid #ddd; border-radius: 8px; font-size: 1rem; flex: 1; }
    input:focus { border-color: #1976d2; outline: none; }
    .spinner { color: #1976d2; font-size: 0.9rem; }
    .results ul { list-style: none; padding: 0; }
    .results li { padding: 0.5rem 0.75rem; border-bottom: 1px solid #eee; background: white; }
    .results li:first-child { border-radius: 8px 8px 0 0; }
    .results li:last-child { border-radius: 0 0 8px 8px; border-bottom: none; }
    .hint { color: #999; text-align: center; padding: 1rem; }
    .realtime { margin-top: 2rem; }
  `]
})
export class SearchComponent {
  // TODO: Inject SearchService and RealtimeService

  // TODO: Create signal for search results
  readonly results = signal<string[]>([]);
  // TODO: Create signal for isSearching
  readonly isSearching = signal(false);

  // TODO: Create an RxJS Subject for search terms
  // TODO: Use fromEvent to capture input events
  // TODO: Pipe through debounceTime, distinctUntilChanged, switchMap
  // TODO: Subscribe and update signals

  // TODO: Handle real-time messages
  // TODO: Clean up subscriptions in ngOnDestroy
}
