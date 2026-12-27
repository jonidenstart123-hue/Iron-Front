using UnityEngine;

namespace IronFront.Player
{
    /// <summary>
    /// Enforces strict first-person gameplay camera. No third-person toggle in gameplay.
    /// </summary>
    public class FirstPersonCamera : MonoBehaviour
    {
        [Header("FOV")]
        public Camera cam;
        public float baseFov = 70f;
        public float adsFov = 55f;
        public float fovLerpSpeed = 12f;

        [Header("Recoil")]
        public Vector2 recoilOffset; // x=pitch, y=yaw
        public float recoilReturnSpeed = 10f;

        [Header("Bob")]
        public float bobAmount = 0.03f;
        public float bobSpeed = 7f;
        private float _bobTimer;
        private Vector3 _localStart;

        private void Awake()
        {
            if (cam == null) cam = GetComponent<Camera>();
            if (cam != null) cam.fieldOfView = baseFov;
            _localStart = transform.localPosition;
        }

        private void LateUpdate()
        {
            if (cam == null) return;
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, baseFov, Time.deltaTime * fovLerpSpeed);
            recoilOffset = Vector2.Lerp(recoilOffset, Vector2.zero, Time.deltaTime * recoilReturnSpeed);
        }

        public void SetAds(bool ads, float targetAdsFov)
        {
            if (cam == null) return;
            float target = ads ? targetAdsFov : baseFov;
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, target, Time.deltaTime * fovLerpSpeed);
        }

        public void ApplyRecoil(float pitch, float yaw)
        {
            recoilOffset += new Vector2(-pitch, yaw);
        }

        public void ApplyBob(float speedNormalized)
        {
            if (speedNormalized <= 0.01f)
            {
                _bobTimer = 0f;
                transform.localPosition = Vector3.Lerp(transform.localPosition, _localStart, Time.deltaTime * 6f);
                return;
            }
            _bobTimer += Time.deltaTime * bobSpeed * Mathf.Lerp(0.7f, 1.3f, speedNormalized);
            float x = Mathf.Sin(_bobTimer * 0.5f) * bobAmount * speedNormalized;
            float y = Mathf.Cos(_bobTimer) * bobAmount * speedNormalized;
            transform.localPosition = Vector3.Lerp(transform.localPosition, _localStart + new Vector3(x, y, 0), Time.deltaTime * 8f);
        }
    }
}
