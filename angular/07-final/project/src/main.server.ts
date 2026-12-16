import { BootstrapContext, bootstrapApplication } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { AppComponent } from './app/app.component';
import { routes } from './app/app.routes';

// TODO: Configure SSR with provideServerRendering and withRoutes from '@angular/ssr'
const bootstrap = (context: BootstrapContext) =>
  bootstrapApplication(AppComponent, { providers: [provideRouter(routes)] }, context);

export default bootstrap;
