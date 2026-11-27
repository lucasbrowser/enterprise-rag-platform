import { Component } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';

@Component({
  selector: 'app-root',
  standalone: true,
  template: '<main><h1>Enterprise RAG Platform</h1><p>Base da aplicação web.</p></main>',
})
class AppComponent {}

bootstrapApplication(AppComponent).catch((error: unknown) => console.error(error));
