# GitHub Profile | NgoTanLoi01
## Cài đặt và vận hành

Bộ này giữ nội dung README gốc và thay mục 05 bằng bốn SVG được lưu trong repository. Không cần Vercel, dịch vụ GitHub Readme Stats, dịch vụ Streak hay bot Snake bên ngoài cho mục 05.

### 1. Chuẩn bị

- Đăng nhập tài khoản GitHub **NgoTanLoi01**.
- Profile repository: https://github.com/NgoTanLoi01/NgoTanLoi01
- Tên repository phải giống tên người dùng; repository phải public để README hiện trên profile.
- Giải nén ZIP. Giữ đúng toàn bộ cấu trúc thư mục bên dưới, kể cả thư mục ẩn `.github`.

```text
NgoTanLoi01/
├── README.md
├── HUONG-DAN.md
├── .github/
│   └── workflows/
│       └── profile-stats.yml
├── scripts/
│   └── generate_profile.py
├── tests/
│   └── test_profile.py
└── assets/
    ├── github-stats.svg
    ├── top-languages.svg
    ├── contribution-graph.svg
    └── snake.svg
```

### 2. Đưa file lên GitHub

**Cách khuyên dùng: Git (đặc biệt với thư mục ẩn .github)**

1. Mở Terminal và clone repository hiện tại (nếu đã clone thì bỏ bước clone).

```bash
git clone https://github.com/NgoTanLoi01/NgoTanLoi01.git
cd NgoTanLoi01
```

2. Sao lưu README hiện tại nếu cần. Chép nội dung ZIP đã giải nén vào thư mục vừa clone, thay thế README.md; không xóa các file hiện có khác.
3. Chạy:

```bash
git status
git add README.md HUONG-DAN.md .github/workflows/profile-stats.yml scripts/generate_profile.py tests/test_profile.py assets/github-stats.svg assets/top-languages.svg assets/contribution-graph.svg assets/snake.svg
git commit -m "feat(profile): add self-hosted activity cards"
git push
```

Nếu Git báo cần pull do người khác hoặc workflow đã cập nhật, thực hiện `git pull --rebase`, giải quyết xung đột nếu có rồi push lại. Không dùng force push.

**Cách dùng giao diện GitHub**

- Mở repository → Add file → Upload files. Upload các file/thư mục cần thiết và commit lên nhánh mặc định (thường là main).
- Nếu trình duyệt bỏ qua thư mục ẩn, dùng Add file → Create new file; nhập chính xác tên `.github/workflows/profile-stats.yml` rồi dán nội dung workflow. Kiểm tra tab Code có đủ file trên cây thư mục.
- Cần upload cả scripts, tests và assets, không chỉ README.

Các SVG đi kèm là trạng thái **Awaiting GitHub data**, không phải thống kê thực. Chúng sẽ được thay trong lần chạy workflow thành công.

### 3. Kích hoạt Actions

1. Vào repository → **Actions**. Nếu thấy yêu cầu Enable workflows, bật workflow.
2. Vào **Settings → Actions → General**. Cho phép Actions nếu đang bị tắt. Workflow tự yêu cầu `contents: write` để commit ảnh; nếu thiết lập tổ chức hạn chế quyền ghi, cần cho phép theo chính sách của repository. Không cần bật quyền tạo pull request.
3. Trong tab Actions, chọn **Refresh profile statistics**.
4. Nhấn **Run workflow**, chọn nhánh mặc định và xác nhận.
5. Mở run và xem từng bước. Khi cả run xanh, mở tab Code, thư mục assets: ảnh phải được thay bằng số liệu thật, có commit “chore(profile): refresh GitHub activity SVGs”.
6. Kiểm tra https://github.com/NgoTanLoi01. GitHub có thể cache ảnh trong một thời gian ngắn.

### 4. Token: bắt đầu không cần cấu hình secret riêng

Workflow mặc định dùng token tự động của GitHub Actions để gọi GitHub GraphQL và dùng quyền contents: write để push. Do token tích hợp bị giới hạn theo repository, quyền đọc dữ liệu người dùng có thể khác nhau; nếu log xuất hiện lỗi GraphQL / HTTP 401, 403, hoặc dữ liệu repository ngoài profile không đầy đủ, tạo token đọc dữ liệu riêng:

1. Vào https://github.com/settings/tokens (Personal access tokens).
2. Tạo classic PAT có thời hạn, không cấp quyền `repo` hay `workflow` chỉ để lấy thống kê public. Bắt đầu với token không có scope để đọc dữ liệu công khai; nếu GitHub API cần quyền đọc hồ sơ, thêm `read:user` sau khi cân nhắc. Có thể dùng fine-grained PAT nếu phù hợp với quyền truy cập API của tài khoản.
3. Trong repository profile: **Settings → Secrets and variables → Actions → New repository secret**.
4. Name: `PROFILE_TOKEN`. Value: token vừa tạo.
5. Chạy lại workflow thủ công.

Không dán token vào README hoặc mã nguồn. Secret này chỉ được truyền vào bước lấy dữ liệu, không dùng làm token push. Nếu bật hiển thị đóng góp riêng tư hoặc cấp thêm quyền đọc, tổng đóng góp có thể bao gồm số đếm private mà GitHub cho phép nhìn thấy; không có tên repository private, tên commit hoặc dữ liệu chi tiết private trong ảnh. Kiểm tra trước khi công khai.

### 5. Lịch tự động

```yaml
schedule:
  - cron: '17 23 * * *'
```

Mục tiêu: 06:17 sáng hằng ngày theo giờ Việt Nam (23:17 UTC ngày trước). Thời điểm thực tế có thể trễ do GitHub xếp hàng. Lịch chỉ chạy từ nhánh mặc định; workflow cũng có Run workflow để chạy ngay. GitHub có thể tự tạm dừng lịch trên public repo không hoạt động trong thời gian dài; bật lại nếu thấy thông báo.

Nếu dữ liệu không đổi, workflow không commit. Khi API lỗi hoặc test lỗi, workflow dừng trước bước push và giữ ảnh của lần chạy thành công gần nhất trong repository.

### 6. Cách đọc số liệu

| File | Nội dung |
| --- | --- |
| github-stats.svg | Tổng đóng góp trong kỳ 1 năm từ API, số repository public do tài khoản sở hữu (không tính fork), tổng stars trên nhóm repo này, followers, chuỗi ngày đóng góp hiện tại và dài nhất trong kỳ. |
| top-languages.svg | Tỷ lệ theo số repository public có primary language, không phải tỷ lệ dòng code hay số byte. Không tính fork và repo không có primary language. |
| contribution-graph.svg | Heatmap đóng góp theo ngày trong kỳ API trả về, màu theo số đóng góp tương đối trong kỳ. |
| snake.svg | Snake chạy theo đường zíc zắc qua contribution calendar và đổi các ô đã đi qua về màu nền. Nếu trình xem không chạy SVG animation, biểu đồ và đầu snake tĩnh vẫn hiện. |

Mọi ảnh dùng bảng màu Midnight Navy, Electric Cyan, Purple, được tạo bằng Python standard library. Không cài thêm pip package khi chạy workflow.

### 7. Xử lý lỗi

| Triệu chứng | Cách xử lý |
| --- | --- |
| Workflow không xuất hiện | Kiểm tra đường dẫn .github/workflows/profile-stats.yml và nhánh mặc định. |
| Run workflow không có hoặc job bị skip | Chọn nhánh mặc định, bảo đảm tài khoản có quyền ghi và Actions được bật. |
| API 401/403/GraphQL error | Kiểm tra giới hạn API, quyền token; dùng secret PROFILE_TOKEN nếu token tích hợp không đủ quyền. Không in token vào log. |
| git push báo 403 | Kiểm tra quyền contents: write, quyền Actions của repo/tổ chức. |
| git push bị branch protection/ruleset chặn | Workflow này push trực tiếp ảnh lên nhánh mặc định; nếu chính sách bắt buộc PR, hãy giữ chính sách và điều chỉnh workflow thành quy trình PR riêng. |
| push rejected/non-fast-forward | Có cập nhật đồng thời; chạy lại workflow trên nhánh mặc định. |
| Ảnh vẫn Awaiting GitHub data | Kiểm tra run đầu tiên đã thành công và các ảnh mới đã được commit. |
| Ảnh snake không chạy | Trình xem có thể không hỗ trợ animation SVG hoặc GitHub cache. Mở trực tiếp SVG để kiểm tra. |
| Banner, icon kỹ năng, badge lượt xem không tải | Các phần ngoài mục 05 vẫn dùng dịch vụ bên thứ ba như thiết kế cũ; đó là giới hạn của bản này. |

### 8. Kiểm tra kỹ thuật

Chạy từ thư mục repository:

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/generate_profile.py tests/test_profile.py
```

Kiểm tra đã thực hiện lúc đóng gói: YAML parse và đối chiếu cấu trúc bằng PyYAML BaseLoader (giữ key on), kiểm tra Bash bằng bash -n, py_compile, 6 unit tests với fixture gồm dữ liệu rỗng, ký tự XML đặc biệt, phân trang API giả lập, SVG/animation, streak và liên kết README. Tất cả pass. Không có actionlint trong môi trường đóng gói; chưa xác thực với GitHub Actions thực tế hoặc dữ liệu account thật. Unit test sử dụng fixture giả lập, không gửi API.

Để kiểm tra live trên máy cục bộ, đặt PROFILE_TOKEN bằng cách an toàn trong môi trường shell rồi chạy `python3 scripts/generate_profile.py`; không chạy `--placeholders` trên repository đang có số liệu thật vì tùy chọn đó thay ảnh bằng trạng thái chờ. Có thể dùng `--output /path/to/temp` để xem thử mà không sửa assets.

### Tài liệu chính thức

- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- https://docs.github.com/en/actions/concepts/security/github_token
- https://docs.github.com/en/graphql/reference/users
- https://github.com/actions/checkout
