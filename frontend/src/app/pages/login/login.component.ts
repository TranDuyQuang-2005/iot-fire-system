import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject } from '@angular/core';
import { Appearance } from '../../presentation/appearance';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { PushNotificationService } from '../../core/push-notification.service';

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './login.component.html',
  styleUrls: ['./login.component.css']
})
export class LoginComponent {
  readonly ui = inject(Appearance);
  username = '';
  password = '';
  error = '';
  loading = false;

  private auth = inject(AuthService);
  private router = inject(Router);
  private push = inject(PushNotificationService);

  login() {
    this.loading = true;
    this.error = '';
    this.auth.login(this.username, this.password).subscribe({
      next: async () => {
        await this.router.navigateByUrl('/');
        await this.push.initializeAfterLogin(true);
      },
      error: (error: HttpErrorResponse) => {
        if (error.status === 401)
          this.error = 'Tên đăng nhập hoặc mật khẩu không đúng.';
        else if (error.status === 0)
          this.error = 'Không thể kết nối đến hệ thống. Vui lòng kiểm tra mạng hoặc thử lại sau.';
        else if (error.status >= 500)
          this.error = 'Hệ thống đang tạm thời gián đoạn. Vui lòng thử lại sau.';
        else
          this.error = 'Không thể hoàn tất đăng nhập. Vui lòng thử lại.';
        this.loading = false;
      }
    });
  }
}
