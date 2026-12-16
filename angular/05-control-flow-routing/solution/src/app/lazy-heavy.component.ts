import { Component } from '@angular/core';

@Component({
  selector: 'app-lazy-heavy',
  template: `
    <div class="heavy">
      <h3>Analytics Dashboard</h3>
      <p>This component was lazy-loaded using &#64;defer.</p>
      <div class="stats">
        <div class="stat">
          <span class="value">1,234</span>
          <span class="label">Total Products</span>
        </div>
        <div class="stat">
          <span class="value">89%</span>
          <span class="label">Satisfaction</span>
        </div>
        <div class="stat">
          <span class="value">\$45.2K</span>
          <span class="label">Revenue</span>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .heavy { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 8px; padding: 1.5rem; margin-top: 1rem; }
    .heavy h3 { margin-bottom: 0.5rem; }
    .stats { display: flex; gap: 2rem; margin-top: 1rem; }
    .stat { text-align: center; }
    .value { display: block; font-size: 1.5rem; font-weight: bold; }
    .label { font-size: 0.8rem; opacity: 0.9; }
  `]
})
export class LazyHeavyComponent {}
