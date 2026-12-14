/* nilm_knn.c — kNN có ngưỡng loại bỏ (dịch từ Knn của python/nilm_ref.py)
 *
 * Biên số (đặc trưng 0…65535, mean 0…65535, std ≥ 1):
 *   |z| ≤ 65535 · 256 = 1,68·10^7 (int32); |za − zb| ≤ 3,4·10^7; khoảng cách ≤ 3 · (3,4·10^7)² ≈ 3,4·10^15 (int64);
 *   tổng khoảng cách ≤ 2016 cặp · 3,4·10^15 ≈ 6,8·10^18 < 9,2·10^18 (int64) khi tập học ≤ 64 mẫu;
 *   tổng bình phương độ lệch ≤ 64 · 65535² ≈ 2,7·10^11 (int64).
 * z không lưu sẵn (64 × 3 z = 768 B ngăn xếp, vượt C2): tính lại từ mẫu thô mỗi lần dùng. */
#include "nilm_knn.h"

#include "dsp_isqrt.h"

_Static_assert(NILM_TRAIN_MAX <= 64U, "tổng khoảng cách các cặp phải nằm trong int64 (xem biên ở đầu file)");
_Static_assert(NILM_KNN_K >= 1U && NILM_KNN_K <= 8U, "k ngoài dải");

void nilm_knn_feat(int32_t dp, int32_t dq, int32_t dh3, int32_t x[3])
{
    const int32_t v[3] = {dp, dq, dh3};
    for (uint32_t j = 0; j < 3U; j++) {
        const int64_t a = v[j] < 0 ? -(int64_t)v[j] : (int64_t)v[j];
        x[j] = a > NILM_FEAT_MAX ? NILM_FEAT_MAX : (int32_t)a;
    }
}

void nilm_knn_z(const nilm_knn_t *k, const int32_t x[3], int32_t z[3])
{
    for (uint32_t j = 0; j < 3U; j++) {
        /* x kẹp về 0…65535 (người gọi luôn truyền trong dải; kẹp để không bao giờ tràn), mean cũng trong dải đó:
         * |x − mean| · 256 ≤ 1,68·10^7 vừa int32 → chia 32 bit bằng lệnh SDIV (chia int64 là hàm thư viện ~100 chu kỳ,
         * fit 64 mẫu gọi ~12 nghìn lần). Chia của C làm tròn về 0, như cdiv của Python. */
        const int32_t v = x[j] < 0 ? 0 : (x[j] > NILM_FEAT_MAX ? NILM_FEAT_MAX : x[j]);
        z[j] = (v - k->mean[j]) * NILM_Z_SCALE / k->std[j];
    }
}

int64_t nilm_knn_dist(const int32_t za[3], const int32_t zb[3])
{
    int64_t s = 0;
    for (uint32_t j = 0; j < 3U; j++) {
        const int64_t d = (int64_t)za[j] - zb[j];
        s += d * d;
    }
    return s;
}

/* z-score của mẫu thứ i trong tập học */
static void knn_z_of(const nilm_knn_t *k, const nilm_smp_t *m, int32_t z[3])
{
    const int32_t x[3] = {m->dp_dW, m->dq_dvar, m->dh3_mA};
    nilm_knn_z(k, x, z);
}

/* Giá trị chiều j của mẫu */
static int32_t knn_dim(const nilm_smp_t *m, uint32_t j)
{
    if (j == 0U) {
        return m->dp_dW;
    }
    return j == 1U ? m->dq_dvar : m->dh3_mA;
}

/* mean và std (≥ 1) của n mẫu */
static void knn_fit_stats(nilm_knn_t *k, const nilm_train_t *t, uint8_t n)
{
    for (uint32_t j = 0; j < 3U; j++) {
        int64_t acc = 0;
        for (uint32_t i = 0; i < n; i++) {
            acc += knn_dim(&t->smp[i], j);
        }
        k->mean[j] = (int32_t)(acc / (int64_t)n);
        acc = 0;
        for (uint32_t i = 0; i < n; i++) {
            const int64_t d = (int64_t)knn_dim(&t->smp[i], j) - k->mean[j];
            acc += d * d;
        }
        const uint32_t s = dsp_isqrt64((uint64_t)(acc / (int64_t)n));
        k->std[j] = s < 1U ? 1 : (int32_t)s;
    }
}

void nilm_knn_fit(nilm_knn_t *k, const nilm_train_t *t)
{
    const uint8_t n = t->n <= NILM_TRAIN_MAX ? t->n : (uint8_t)NILM_TRAIN_MAX;
    for (uint32_t j = 0; j < 3U; j++) {
        k->mean[j] = 0;
        k->std[j] = 1;
    }
    k->reject = NILM_REJECT_NONE;
    for (uint32_t c = 0; c < NILM_CLASS_MAX; c++) {
        k->reject_of[c] = NILM_REJECT_NONE;
    }
    k->n = 0U;
    if (n == 0U) {
        return;
    }
    knn_fit_stats(k, t, n);
    int64_t tot[NILM_CLASS_MAX] = {0};      /* tổng khoảng cách các cặp cùng lớp */
    uint16_t cnt[NILM_CLASS_MAX] = {0};     /* số cặp, ≤ 2016 */
    for (uint32_t a = 0; a < n; a++) {
        const uint8_t ca = t->smp[a].cls;
        if (ca >= NILM_CLASS_MAX) {
            continue;                       /* tập hỏng (đã chặn bởi nilm_train_valid): bỏ, không ghi tràn */
        }
        int32_t za[3];
        knn_z_of(k, &t->smp[a], za);
        for (uint32_t b = a + 1U; b < n; b++) {
            if (t->smp[b].cls != ca) {
                continue;
            }
            int32_t zb[3];
            knn_z_of(k, &t->smp[b], zb);
            tot[ca] += nilm_knn_dist(za, zb);
            cnt[ca]++;
        }
    }
    int64_t total = 0;
    int64_t pairs = 0;
    for (uint32_t c = 0; c < NILM_CLASS_MAX; c++) {
        total += tot[c];
        pairs += cnt[c];
    }
    if (pairs > 0) {
        k->reject = NILM_REJECT_MULT * (total / pairs);
    }
    for (uint32_t c = 0; c < NILM_CLASS_MAX; c++) {
        k->reject_of[c] = k->reject;
        if (cnt[c] > 0U) {
            const int64_t r = NILM_REJECT_MULT * (tot[c] / (int64_t)cnt[c]);
            k->reject_of[c] = r > k->reject ? r : k->reject;
        }
    }
    k->n = n;
}

int8_t nilm_knn_classify(const nilm_knn_t *k, const nilm_train_t *t, const int32_t x[3], int64_t *best)
{
    *best = 0;
    if (t->n == 0U || t->n > NILM_TRAIN_MAX || k->n != t->n) {
        return -1;
    }
    int32_t zx[3];
    nilm_knn_z(k, x, zx);
    /* k láng giềng gần nhất theo (khoảng cách, chỉ số) như sorted() của Python: i tăng dần nên bằng nhau thì đứng sau */
    int64_t nd[NILM_KNN_K];
    uint8_t ni[NILM_KNN_K];
    uint32_t nn = 0;
    for (uint8_t i = 0; i < t->n; i++) {
        int32_t zi[3];
        knn_z_of(k, &t->smp[i], zi);
        const int64_t d = nilm_knn_dist(zx, zi);
        uint32_t pos = nn;
        while (pos > 0U && nd[pos - 1U] > d) {
            pos--;
        }
        if (pos >= NILM_KNN_K) {
            continue;
        }
        for (uint32_t j = nn < NILM_KNN_K ? nn : NILM_KNN_K - 1U; j > pos; j--) {
            nd[j] = nd[j - 1U];
            ni[j] = ni[j - 1U];
        }
        nd[pos] = d;
        ni[pos] = i;
        if (nn < NILM_KNN_K) {
            nn++;
        }
    }
    *best = nd[0];
    const uint8_t c0 = t->smp[ni[0]].cls;
    if (c0 >= NILM_CLASS_MAX || nd[0] > k->reject_of[c0]) {
        return -1;
    }
    /* chỉ láng giềng nằm trong ngưỡng của lớp nó mới bỏ phiếu; hòa → lớp của láng giềng gần nhất trong nhóm thắng */
    uint8_t near[NILM_KNN_K];
    uint8_t votes[NILM_CLASS_MAX] = {0};
    uint32_t n_near = 0;
    for (uint32_t j = 0; j < nn; j++) {
        const uint8_t c = t->smp[ni[j]].cls;
        if (c < NILM_CLASS_MAX && nd[j] <= k->reject_of[c]) {
            near[n_near++] = c;
            votes[c]++;
        }
    }
    uint8_t top = 0;
    for (uint32_t j = 0; j < n_near; j++) {
        top = votes[near[j]] > top ? votes[near[j]] : top;
    }
    for (uint32_t j = 0; j < n_near; j++) {
        if (votes[near[j]] == top) {
            return (int8_t)near[j];
        }
    }
    return -1;
}
