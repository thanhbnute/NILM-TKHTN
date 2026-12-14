/* test_nilm.c — Test đơn vị của App/nilm (Decimator, Detector, tập học, kNN, Nilm).
 * Phần so từng bit với python/nilm_ref.py nằm ở test_nilm_vectors.c. */
#include "app_config.h"
#include "meas_frame.h"
#include "nilm_dec.h"
#include "tcheck.h"

TEST(nilm_dec_qfix)
{
    CHECK_EQ(nilm_dec_qfix(13850, -57, 5013), -1);   /* ấm đun 1,4 kW ở 50,13 Hz: Q đo −57 dvar → ≈ 0 */
    CHECK_EQ(nilm_dec_qfix(13850, -57, 0), -57);     /* f = 0 (mất áp): không hiệu chỉnh */
    CHECK_EQ(nilm_dec_qfix(10000, 0, 4990), -31);    /* −31,37 làm tròn về 0 như cdiv, không phải −32 */
    CHECK_EQ(nilm_dec_qfix(48000, 0, 5200), 3012);   /* tích 48000·200·329 = 3,16·10⁹ vượt int32 */
}
