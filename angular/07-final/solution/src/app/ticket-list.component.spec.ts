import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TicketListComponent } from './ticket-list.component';

describe('TicketListComponent', () => {
  it('should create', async () => {
    TestBed.configureTestingModule({
      imports: [TicketListComponent],
      providers: [provideRouter([])]
    });
    const fixture = TestBed.createComponent(TicketListComponent);
    await fixture.whenStable();
    expect(fixture.componentInstance).toBeTruthy();
    expect(fixture.nativeElement.textContent).toContain('Tickets');
  });
});
