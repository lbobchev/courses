import { Component, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { Subject, fromEvent, Subscription } from 'rxjs';
import { debounceTime, distinctUntilChanged, switchMap, map, tap } from 'rxjs/operators';
import { SearchService } from './search.service';
import { RealtimeService } from './realtime.service';

@Component({
  selector: 'app-search',
  imports: [],
  template: `
    <h2>Typeahead Search</h2>

    <div class="search-box">
      <input
        type="text"
        placeholder="Search for Angular topics..."
        #searchInput
      />
      @if (isSearching()) {
        <span class="spinner">Searching...</span>
      }
    </div>

    <div class="results">
      @if (results().length > 0) {
        <ul>
          @for (item of results(); track item) {
            <li>{{ item }}</li>
          }
        </ul>
      } @else if (searchTerm().length > 0 && !isSearching()) {
        <p class="no-results">No results found for "{{ searchTerm() }}"</p>
      } @else {
        <p class="hint">Start typing to search...</p>
      }
    </div>

    <div class="realtime">
      <h3>Real-Time Updates</h3>
      <div class="controls">
        <button (click)="toggleRealtime()">
          {{ rtService.isConnected() ? 'Disconnect' : 'Connect' }}
        </button>
        <input #msgInput type="text" placeholder="Send a message" (keydown.enter)="sendMessage(msgInput.value); msgInput.value = ''" />
        <button (click)="sendMessage(msgInput.value); msgInput.value = ''">Send</button>
      </div>

      @if (rtService.messages().length > 0) {
        <div class="messages">
          @for (msg of rtService.messages(); track $index) {
            <div class="msg">{{ msg }}</div>
          }
        </div>
      } @else {
        <p class="hint">No messages yet. Connect to receive updates.</p>
      }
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
    .results li:hover { background: #e3f2fd; }
    .hint { color: #999; text-align: center; padding: 1rem; }
    .no-results { color: #d32f2f; text-align: center; padding: 1rem; }
    .realtime { margin-top: 2rem; padding: 1rem; background: #f3e5f5; border-radius: 8px; }
    .controls { display: flex; gap: 0.5rem; margin: 0.5rem 0; }
    .controls button { padding: 0.5rem 1rem; border: none; border-radius: 4px; cursor: pointer; background: #7b1fa2; color: white; }
    .messages { max-height: 200px; overflow-y: auto; }
    .msg { padding: 0.35rem 0.5rem; background: white; border-radius: 4px; margin: 0.25rem 0; font-size: 0.9rem; }
  `]
})
export class SearchComponent implements OnInit, OnDestroy {
  private searchService = inject(SearchService);
  rtService = inject(RealtimeService);

  results = signal<string[]>([]);
  isSearching = signal(false);
  searchTerm = signal('');

  private searchSubject = new Subject<string>();
  private subscriptions: Subscription[] = [];

  ngOnInit(): void {
    const search$ = this.searchSubject.pipe(
      debounceTime(300),
      distinctUntilChanged(),
      tap(term => {
        this.searchTerm.set(term);
        this.isSearching.set(true);
      }),
      switchMap(term => this.searchService.search(term)),
      tap(() => this.isSearching.set(false))
    );

    this.subscriptions.push(
      search$.subscribe(results => this.results.set(results))
    );

    const input = document.querySelector('input[type="text"]');
    if (input) {
      const input$ = fromEvent<InputEvent>(input, 'input').pipe(
        map(event => (event.target as HTMLInputElement).value)
      );
      this.subscriptions.push(
        input$.subscribe(term => this.searchSubject.next(term))
      );
    }
  }

  toggleRealtime(): void {
    if (this.rtService.isConnected()) {
      this.rtService.disconnect();
    } else {
      this.rtService.connect('wss://echo.websocket.org');
    }
  }

  sendMessage(msg: string): void {
    if (msg.trim()) {
      this.rtService.send(msg);
    }
  }

  ngOnDestroy(): void {
    this.subscriptions.forEach(sub => sub.unsubscribe());
    this.searchSubject.complete();
  }
}
