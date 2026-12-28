using UnityEngine;

namespace IronFront.Maps
{
    /// <summary>
    /// Code-generated albedo + normal textures for the runtime map materials (sandstone masonry,
    /// paving, plaster, wood planks, brushed metal, barrels, glass). Deterministic per material id;
    /// no imported assets. Textures are tileable grayscale detail maps multiplied by the material
    /// base color, so the palette stays authored in Tools/ModelForge.
    /// </summary>
    public static class ProceduralMaterials
    {
        public const int Size = 128;

        private enum Kind { Masonry, MasonryFine, Paving, PavingFine, Plaster, Wood, Metal, Barrel, Glass }

        // ------------------------------------------------------------------ classification
        public static float TileSizeFor(string materialName, string surface)
        {
            string n = (materialName ?? "").ToLowerInvariant();
            switch (Classify(n, surface))
            {
                case Kind.Paving: return 3.6f;
                case Kind.PavingFine: return 2.0f;
                case Kind.Masonry: return 2.8f;
                case Kind.MasonryFine: return 1.9f;
                case Kind.Wood: return n.Contains("crate") ? 1.25f : 2.0f;
                case Kind.Metal: return 1.5f;
                case Kind.Barrel: return 1.1f;
                case Kind.Glass: return 2.0f;
                default: return 2.2f;
            }
        }

        private static Kind Classify(string n, string surface)
        {
            if (n.Contains("floor_line")) return Kind.PavingFine;
            if (n.Contains("crate")) return Kind.Wood;
            if (n.Contains("special_top")) return Kind.Wood;
            if (n.Contains("barrel")) return Kind.Barrel;
            if (n.Contains("metal")) return Kind.Metal;
            if (n.Contains("glass")) return Kind.Glass;
            if (n.Contains("trim") || n.Contains("roof")) return Kind.MasonryFine;
            if (n.Contains("floor")) return Kind.Paving;
            if (n.Contains("wall") || n.Contains("perimeter") || n.Contains("pillar") || n.Contains("special")) return Kind.Masonry;
            if (n.Contains("barrier") || n.Contains("accent")) return Kind.Plaster;
            string s = (surface ?? "").ToLowerInvariant();
            if (s == "wood") return Kind.Wood;
            if (s == "metal") return Kind.Metal;
            if (s == "glass") return Kind.Glass;
            if (s == "sand") return Kind.Paving;
            return Kind.Masonry;
        }

        // ------------------------------------------------------------------ entry point
        /// <summary>Generates and binds albedo + normal textures on a runtime-created material.</summary>
        public static void Apply(Material mat, string materialName, string surface)
        {
            if (mat == null) return;
            try
            {
                Kind kind = Classify((materialName ?? "").ToLowerInvariant(), surface);
                int seed = (int)(HashString(materialName ?? "mat") & 0x7FFFFFFFu);
                int s = Size;
                var albedo = new Color32[s * s];
                var height = new float[s * s];
                double tintSum = 0d;

                for (int y = 0; y < s; y++)
                {
                    float v = (y + 0.5f) / s;
                    for (int x = 0; x < s; x++)
                    {
                        float u = (x + 0.5f) / s;
                        Eval(kind, u, v, seed, out float tint, out float h);
                        tint = Mathf.Clamp(tint, 0.08f, 1f);
                        h = Mathf.Clamp01(h);
                        byte b = (byte)Mathf.RoundToInt(tint * 255f);
                        albedo[y * s + x] = new Color32(b, b, b, 255);
                        height[y * s + x] = h;
                        tintSum += tint;
                    }
                }

                // Compensate the darkening from the grayscale detail map so the authored palette holds.
                float meanTint = Mathf.Clamp((float)(tintSum / (s * s)), 0.5f, 1f);
                float boost = Mathf.Clamp(1f / meanTint, 1f, 1.3f);

                var albedoTex = new Texture2D(s, s, TextureFormat.RGBA32, true, false)
                {
                    name = (materialName ?? "mat") + "_Albedo",
                    wrapMode = TextureWrapMode.Repeat,
                    filterMode = FilterMode.Bilinear,
                    anisoLevel = 4
                };
                albedoTex.SetPixels32(albedo);
                albedoTex.Apply(true, false);

                Texture2D normalTex = BuildNormal(height, s, kind, materialName);

                if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", albedoTex);
                if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", albedoTex);
                if (mat.HasProperty("_BumpMap"))
                {
                    mat.SetTexture("_BumpMap", normalTex);
                    mat.SetFloat("_BumpScale", BumpScale(kind));
                    mat.EnableKeyword("_NORMALMAP");
                }
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", Boost(mat.GetColor("_BaseColor"), boost));
                if (mat.HasProperty("_Color")) mat.SetColor("_Color", Boost(mat.GetColor("_Color"), boost));
            }
            catch (System.Exception e)
            {
                Debug.LogWarning("[ProceduralMaterials] " + materialName + " fell back to flat color: " + e.Message);
            }
        }

        private static Color Boost(Color c, float k)
        {
            return new Color(Mathf.Clamp01(c.r * k), Mathf.Clamp01(c.g * k), Mathf.Clamp01(c.b * k), c.a);
        }

        private static float BumpScale(Kind kind)
        {
            switch (kind)
            {
                case Kind.Masonry: return 0.95f;
                case Kind.MasonryFine: return 0.8f;
                case Kind.Paving: return 0.8f;
                case Kind.PavingFine: return 0.7f;
                case Kind.Wood: return 0.75f;
                case Kind.Metal: return 0.45f;
                case Kind.Barrel: return 0.7f;
                case Kind.Glass: return 0.12f;
                default: return 0.55f;
            }
        }

        private static float NormalStrength(Kind kind)
        {
            switch (kind)
            {
                case Kind.Masonry: return 4.2f;
                case Kind.MasonryFine: return 3.4f;
                case Kind.Paving: return 3.6f;
                case Kind.PavingFine: return 3.0f;
                case Kind.Wood: return 3.0f;
                case Kind.Metal: return 1.3f;
                case Kind.Barrel: return 2.4f;
                case Kind.Glass: return 0.5f;
                default: return 1.9f;
            }
        }

        // ------------------------------------------------------------------ patterns
        private static void Eval(Kind kind, float u, float v, int seed, out float tint, out float h)
        {
            switch (kind)
            {
                case Kind.Masonry: EvalMasonry(u, v, seed, 4, 3, 0.045f, out tint, out h); break;
                case Kind.MasonryFine: EvalMasonry(u, v, seed, 5, 3, 0.04f, out tint, out h); break;
                case Kind.Paving: EvalSlabs(u, v, seed, 3, 3, 0.03f, out tint, out h); break;
                case Kind.PavingFine: EvalSlabs(u, v, seed, 4, 2, 0.035f, out tint, out h); break;
                case Kind.Wood: EvalWood(u, v, seed, out tint, out h); break;
                case Kind.Metal: EvalMetal(u, v, seed, out tint, out h); break;
                case Kind.Barrel: EvalBarrel(u, v, seed, out tint, out h); break;
                case Kind.Glass: EvalGlass(u, v, seed, out tint, out h); break;
                default: EvalPlaster(u, v, seed, out tint, out h); break;
            }
        }

        private static void EvalMasonry(float u, float v, int seed, int rows, int cols, float jointW, out float tint, out float h)
        {
            float rowF = v * rows;
            int row = Mathf.FloorToInt(rowF);
            float rv = rowF - row;
            float u2 = u * cols + (row & 1) * 0.5f;
            int col = Mathf.FloorToInt(u2);
            float cu = u2 - Mathf.Floor(u2);
            float edgeU = Mathf.Min(cu, 1f - cu);
            float edgeV = Mathf.Min(rv, 1f - rv);
            float edge = Mathf.Min(edgeU, edgeV);

            float grain = Fbm(u, v, 24, 2, seed + 11);
            float blotch = Fbm(u, v, 3, 3, seed + 23);
            float chip = Fbm(u, v, 6, 2, seed + 71);
            int bc = Mod(col, cols);
            float blockVar = Rand(bc, row, seed + 37) * 2f - 1f;   // -1..1
            float blockTone = Rand(bc, row, seed + 53);            // 0..1

            if (edge < jointW)
            {
                // Recessed mortar joint
                tint = 0.50f + 0.10f * (grain - 0.5f) + 0.08f * (blotch - 0.5f);
                h = 0.06f + 0.05f * grain;
            }
            else
            {
                float bevel = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((edge - jointW) / (jointW * 3f)));
                tint = 0.85f + 0.08f * blockVar + 0.07f * (blockTone - 0.5f)
                     + 0.10f * (grain - 0.5f) + 0.10f * (blotch - 0.5f);
                if (chip < 0.32f) tint -= 0.06f; // weather pits
                h = 0.36f + 0.54f * bevel + 0.10f * (grain - 0.5f) + 0.06f * (chip - 0.5f);
            }
        }

        private static void EvalSlabs(float u, float v, int seed, int rows, int cols, float jointW, out float tint, out float h)
        {
            float colF = u * cols;
            float rowF = v * rows;
            int col = Mathf.FloorToInt(colF);
            int row = Mathf.FloorToInt(rowF);
            float cu = colF - col;
            float cv = rowF - row;
            float edgeU = Mathf.Min(cu, 1f - cu);
            float edgeV = Mathf.Min(cv, 1f - cv);
            float edge = Mathf.Min(edgeU, edgeV);

            float grain = Fbm(u, v, 16, 2, seed + 5);
            float ripples = Fbm(u, v, 4, 3, seed + 17);
            float sand = Fbm(u, v, 48, 2, seed + 29);
            int sc = Mod(col, cols);
            int sr = Mod(row, rows);
            float slabVar = Rand(sc, sr, seed + 41) * 2f - 1f;

            if (edge < jointW)
            {
                tint = 0.54f + 0.10f * (grain - 0.5f) + 0.06f * (ripples - 0.5f);
                h = 0.05f + 0.05f * grain;
            }
            else
            {
                float bevel = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((edge - jointW) / (jointW * 2.5f)));
                tint = 0.86f + 0.07f * slabVar + 0.09f * (ripples - 0.5f)
                     + 0.06f * (grain - 0.5f) + 0.05f * (sand - 0.5f);
                h = 0.40f + 0.50f * bevel + 0.08f * (sand - 0.5f) + 0.06f * (ripples - 0.5f);
            }
        }

        private static void EvalPlaster(float u, float v, int seed, out float tint, out float h)
        {
            float big = Fbm(u, v, 3, 3, seed + 3);
            float med = Fbm(u, v, 9, 2, seed + 9);
            float fine = Fbm(u, v, 40, 2, seed + 19);
            tint = 0.84f + 0.14f * (big - 0.5f) + 0.08f * (med - 0.5f) + 0.06f * (fine - 0.5f);
            h = 0.40f + 0.30f * (big - 0.5f) + 0.25f * (med - 0.5f) + 0.12f * (fine - 0.5f);
        }

        private static void EvalWood(float u, float v, int seed, out float tint, out float h)
        {
            const int planks = 4;
            const float gapW = 0.045f;
            float pF = u * planks;
            int plank = Mathf.FloorToInt(pF);
            float pu = pF - plank;
            float edge = Mathf.Min(pu, 1f - pu);

            float grain = Fbm2(u, v, 32, 3, 2, seed + 7);   // long streaks along V (plank length)
            float fine = Fbm2(u, v, 64, 6, 2, seed + 13);
            float ring = Mathf.Sin((u * planks * 3f + grain * 2.2f + plank * 1.7f) * Mathf.PI * 2f);

            if (edge < gapW)
            {
                tint = 0.42f + 0.10f * (fine - 0.5f);
                h = 0.05f + 0.04f * fine;
            }
            else
            {
                float bev = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((edge - gapW) / (gapW * 2f)));
                float plankVar = Rand(Mod(plank, planks), 7, seed + 29);
                tint = 0.85f + 0.10f * (plankVar - 0.5f) + 0.12f * (grain - 0.5f)
                     + 0.08f * (fine - 0.5f) + 0.05f * ring;
                h = 0.36f + 0.44f * bev + 0.22f * (grain - 0.5f) + 0.10f * ring;
            }
        }

        private static void EvalMetal(float u, float v, int seed, out float tint, out float h)
        {
            float fine = Fbm(u, v, 40, 2, seed + 3);
            float brushed = Fbm2(u, v, 2, 40, 2, seed + 11); // horizontal streak
            float blotch = Fbm(u, v, 4, 2, seed + 19);
            tint = 0.86f + 0.10f * (brushed - 0.5f) + 0.10f * (blotch - 0.5f) + 0.06f * (fine - 0.5f);
            h = 0.50f + 0.35f * (brushed - 0.5f) + 0.25f * (fine - 0.5f) + 0.20f * (blotch - 0.5f);
        }

        private static void EvalBarrel(float u, float v, int seed, out float tint, out float h)
        {
            const int staves = 8;
            float sF = u * staves;
            float su = sF - Mathf.Floor(sF);
            float bulge = Mathf.Sin(su * Mathf.PI); // raised stave centre, groove at seams
            float grain = Fbm2(u, v, 24, 4, 2, seed + 5);
            float blotch = Fbm(u, v, 5, 2, seed + 17);
            float hoopD = Mathf.Min(Mathf.Abs(v - 0.22f), Mathf.Abs(v - 0.72f));
            if (hoopD < 0.024f)
            {
                tint = 0.60f + 0.08f * (grain - 0.5f);
                h = 0.86f + 0.06f * (grain - 0.5f);
            }
            else
            {
                tint = 0.84f + 0.12f * (bulge - 0.5f) + 0.09f * (blotch - 0.5f) + 0.07f * (grain - 0.5f);
                h = 0.38f + 0.30f * bulge + 0.14f * (grain - 0.5f) + 0.08f * (blotch - 0.5f);
            }
        }

        private static void EvalGlass(float u, float v, int seed, out float tint, out float h)
        {
            float n = Fbm(u, v, 4, 2, seed + 3);
            float streak = Fbm2(u, v, 3, 24, 2, seed + 11);
            tint = 0.92f + 0.08f * (n - 0.5f) + 0.05f * (streak - 0.5f);
            h = 0.50f + 0.15f * (streak - 0.5f);
        }

        // ------------------------------------------------------------------ normal map
        private static Texture2D BuildNormal(float[] height, int s, Kind kind, string materialName)
        {
            float strength = NormalStrength(kind);
            var px = new Color32[s * s];
            for (int y = 0; y < s; y++)
            {
                int yD = (y - 1 + s) % s;
                int yU = (y + 1) % s;
                for (int x = 0; x < s; x++)
                {
                    int xL = (x - 1 + s) % s;
                    int xR = (x + 1) % s;
                    float dx = (height[y * s + xR] - height[y * s + xL]) * strength;
                    float dy = (height[yU * s + x] - height[yD * s + x]) * strength;
                    float nx = -dx, ny = -dy, nz = 1f;
                    float inv = 1f / Mathf.Sqrt(nx * nx + ny * ny + nz * nz);
                    nx *= inv; ny *= inv; nz *= inv;
                    px[y * s + x] = new Color32(
                        (byte)Mathf.RoundToInt((nx * 0.5f + 0.5f) * 255f),
                        (byte)Mathf.RoundToInt((ny * 0.5f + 0.5f) * 255f),
                        (byte)Mathf.RoundToInt((nz * 0.5f + 0.5f) * 255f),
                        255);
                }
            }
            var tex = new Texture2D(s, s, TextureFormat.RGBA32, true, true)
            {
                name = (materialName ?? "mat") + "_Normal",
                wrapMode = TextureWrapMode.Repeat,
                filterMode = FilterMode.Bilinear,
                anisoLevel = 4
            };
            tex.SetPixels32(px);
            tex.Apply(true, false);
            return tex;
        }

        // ------------------------------------------------------------------ noise helpers
        private static uint HashString(string s)
        {
            uint h = 2166136261u;
            unchecked
            {
                for (int i = 0; i < s.Length; i++)
                {
                    h ^= s[i];
                    h *= 16777619u;
                }
            }
            return h;
        }

        private static uint Hash(int x, int y, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263) ^ (uint)(seed * 1442695041);
                h = (h ^ (h >> 13)) * 1274126177u;
                return h ^ (h >> 16);
            }
        }

        private static float Rand(int x, int y, int seed)
        {
            return (Hash(x, y, seed) & 0x00FFFFFFu) / 16777216f;
        }

        private static int Mod(int a, int m)
        {
            int r = a % m;
            return r < 0 ? r + m : r;
        }

        private static float ValueNoise(float x, float y, int px, int py, int seed)
        {
            int x0 = Mathf.FloorToInt(x);
            int y0 = Mathf.FloorToInt(y);
            float fx = x - x0;
            float fy = y - y0;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            int xa = Mod(x0, px), xb = Mod(x0 + 1, px);
            int ya = Mod(y0, py), yb = Mod(y0 + 1, py);
            float a = Rand(xa, ya, seed);
            float b = Rand(xb, ya, seed);
            float c = Rand(xa, yb, seed);
            float d = Rand(xb, yb, seed);
            return Mathf.Lerp(Mathf.Lerp(a, b, fx), Mathf.Lerp(c, d, fx), fy);
        }

        private static float Fbm(float u, float v, int period, int octaves, int seed)
        {
            return Fbm2(u, v, period, period, octaves, seed);
        }

        private static float Fbm2(float u, float v, int periodX, int periodY, int octaves, int seed)
        {
            float sum = 0f, amp = 0.5f, norm = 0f;
            int px = periodX, py = periodY;
            for (int o = 0; o < octaves; o++)
            {
                sum += ValueNoise(u * px, v * py, px, py, seed + o * 131) * amp;
                norm += amp;
                amp *= 0.5f;
                px *= 2;
                py *= 2;
            }
            return sum / norm;
        }
    }
}
