import { Injectable, computed, signal } from '@angular/core';
import { User } from './ticket.model';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private userSignal = signal<User | null>(this.loadUser());
  readonly currentUser = this.userSignal.asReadonly();
  readonly isLoggedIn = computed(() => this.userSignal() !== null);

  private loadUser(): User | null {
    if (typeof localStorage === 'undefined') return null;
    const stored = localStorage.getItem('currentUser');
    return stored ? JSON.parse(stored) : null;
  }

  async login(username: string): Promise<void> {
    const mockUser: User = { id: 1, username, token: 'mock-jwt-token-' + Date.now() };
    localStorage.setItem('currentUser', JSON.stringify(mockUser));
    this.userSignal.set(mockUser);
  }

  logout(): void {
    localStorage.removeItem('currentUser');
    this.userSignal.set(null);
  }

  getToken(): string | null {
    return this.userSignal()?.token ?? null;
  }
}
