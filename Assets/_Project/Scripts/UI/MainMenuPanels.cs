using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using IronFront.Core;
using IronFront.Data;

namespace IronFront.UI
{
    /// <summary>
    /// Tab panels (INVENTORY / LOADOUT / STORE / NEWS) and the Settings modal for the main menu.
    /// Split in a separate partial file to keep the menu controller readable.
    /// </summary>
    public partial class MainMenuController
    {
        private Text _inventoryAgentText;

        private static readonly string[] PrimaryIds =
        {
            GameIds.Weapons.AKR, GameIds.Weapons.M4, GameIds.Weapons.M4A1, GameIds.Weapons.FAMAS,
            GameIds.Weapons.UMP45, GameIds.Weapons.MP5, GameIds.Weapons.MP7, GameIds.Weapons.P90,
            GameIds.Weapons.AWM, GameIds.Weapons.M40, GameIds.Weapons.M110
        };
        private static readonly string[] SecondaryIds =
        {
            GameIds.Weapons.DesertEagle, GameIds.Weapons.USP, GameIds.Weapons.G22, GameIds.Weapons.P350
        };
        private static readonly string[] MeleeIds =
        {
            GameIds.Weapons.Karambit, GameIds.Weapons.Butterfly, GameIds.Weapons.M9, GameIds.Weapons.Kunai
        };

        // ================================================================== ROOT PANELS
        private void BuildOtherPanels()
        {
            BuildInventoryPanel();
            BuildLoadoutPanel();
            BuildStorePanel();
            BuildNewsPanel();
        }

        private RectTransform CreateTabPanel(int tabIndex, string title, string subtitle)
        {
            var img = UiKit.AddPanel(_contentHost, "Panel_" + title, new Color(0.04f, 0.048f, 0.062f, 0.88f), 14, true);
            var root = img.rectTransform;
            UiKit.Stretch(root);
            _tabPanels[tabIndex] = img.gameObject;
            var anim = img.gameObject.AddComponent<UiPanelAnimator>();
            anim.body = root;
            anim.slide = 16f;

            var h = UiKit.WithShadow(UiKit.AddText(root, "Title", title, 34, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold));
            UiKit.TL(h.rectTransform, 28f, 16f, 700f, 44f);
            var sub = UiKit.AddText(root, "Subtitle", subtitle, 13, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(sub.rectTransform, 30f, 60f, 1010f, 20f);
            var line = UiKit.AddImage(root, "Line", UiKit.White, new Color(1f, 1f, 1f, 0.10f));
            UiKit.TL(line.rectTransform, 28f, 88f, 1052f, 1f);
            return root;
        }

        // ================================================================== INVENTORY
        private void BuildInventoryPanel()
        {
            var root = CreateTabPanel(0, "INVENTORY", "AGENTS  ·  ACCOUNT STATS  ·  OFFLINE COLLECTION");
            const float cardW = 132f, cardH = 196f, gap = 9f;
            for (int i = 0; i < GameIds.Agents.All.Length; i++)
            {
                string id = GameIds.Agents.All[i];
                var agent = _config != null ? _config.GetAgent(id) : null;
                if (agent == null) continue;
                int col = i % 5, row = i / 5;
                float x = 28f + col * (cardW + gap);
                float y = 106f + row * (cardH + gap);

                var card = UiKit.AddRect(root, "AgentCard_" + id);
                UiKit.TL(card, x, y, cardW, cardH);
                var bg = card.gameObject.AddComponent<Image>();
                bg.sprite = UiKit.Round(10);
                bg.type = Image.Type.Sliced;
                bg.color = new Color(1f, 1f, 1f, 0.05f);
                bg.raycastTarget = true;
                var btn = card.gameObject.AddComponent<Button>();
                btn.targetGraphic = bg;
                btn.transition = Selectable.Transition.None;
                var nav = btn.navigation; nav.mode = Navigation.Mode.None; btn.navigation = nav;
                string captured = id;
                btn.onClick.AddListener(() => SelectAgent(captured));
                var fx = card.gameObject.AddComponent<UiButtonFx>();
                fx.bg = bg;
                fx.normalColor = new Color(1f, 1f, 1f, 0.05f);
                fx.hoverColor = new Color(1f, 1f, 1f, 0.14f);
                fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.42f);
                fx.selectedColor = new Color(0.96f, 0.76f, 0.33f, 0.22f);
                fx.hoverScale = 1.025f;
                _agentCardFx.Add(new KeyValuePair<string, UiButtonFx>(id, fx));

                var tex = UiKit.LoadTexture("UI/Previews/Agents/" + id);
                var thumb = UiKit.AddRaw(card, "Thumb", tex);
                UiKit.TL(thumb.rectTransform, 10f, 10f, cardW - 20f, 128f);
                thumb.color = tex != null ? Color.white : new Color(0.15f, 0.17f, 0.2f, 1f);
                UiKit.FitUV(thumb, (cardW - 20f) / 128f);

                var nameT = UiKit.AddText(card, "Name", agent.DisplayName.ToUpperInvariant(), 16, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
                UiKit.TL(nameT.rectTransform, 4f, 142f, cardW - 8f, 24f);
                bool ct = agent.team == TeamId.CT;
                var teamT = UiKit.AddText(card, "Team", ct ? "COUNTER-TERRORIST" : "TERRORIST", 10,
                    ct ? UiKit.Blue : new Color(0.96f, 0.64f, 0.36f, 1f), TextAnchor.MiddleCenter, FontStyle.Bold);
                UiKit.TL(teamT.rectTransform, 4f, 168f, cardW - 8f, 18f);
            }

            // right column: selected operator + service record + how to play
            float rx = 742f, rw = 338f;
            var opCard = UiKit.AddPanel(root, "OperatorCard", new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(opCard.rectTransform, rx, 106f, rw, 204f);
            var opTitle = UiKit.AddText(opCard.transform, "Title", "SELECTED OPERATOR", 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(opTitle.rectTransform, 16f, 12f, 240f, 18f);
            _inventoryAgentText = UiKit.AddText(opCard.transform, "Body", "", 14, new Color(0.86f, 0.89f, 0.93f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            _inventoryAgentText.lineSpacing = 1.12f;
            UiKit.TL(_inventoryAgentText.rectTransform, 16f, 38f, rw - 32f, 158f);

            var statCard = UiKit.AddPanel(root, "StatsCard", new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(statCard.rectTransform, rx, 322f, rw, 260f);
            var stTitle = UiKit.AddText(statCard.transform, "Title", "SERVICE RECORD", 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(stTitle.rectTransform, 16f, 12f, 240f, 18f);
            _inventoryStatsText = UiKit.AddText(statCard.transform, "Body", "", 15, new Color(0.9f, 0.92f, 0.96f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            _inventoryStatsText.lineSpacing = 1.28f;
            UiKit.TL(_inventoryStatsText.rectTransform, 16f, 40f, rw - 32f, 210f);

            var tipCard = UiKit.AddPanel(root, "TipCard", new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(tipCard.rectTransform, rx, 594f, rw, 178f);
            var tipTitle = UiKit.AddText(tipCard.transform, "Title", "HOW TO PLAY", 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(tipTitle.rectTransform, 16f, 12f, 240f, 18f);
            var tipBody = UiKit.AddText(tipCard.transform, "Body",
                "Pick an operator here or in the PLAY dock. Head to LOADOUT to choose your primary, sidearm and blade, then open PLAY to pick a mode and map.",
                13, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
            tipBody.lineSpacing = 1.15f;
            UiKit.TL(tipBody.rectTransform, 16f, 40f, rw - 32f, 124f);
        }

        private void RefreshInventoryStats()
        {
            if (_save != null && _inventoryStatsText != null)
            {
                var d = _save.Data;
                float kd = d.localDeaths > 0 ? (float)d.localKills / d.localDeaths : d.localKills;
                int gunCount = GameIds.Weapons.All.Length - 3;
                _inventoryStatsText.text =
                    $"<color=#98A2B3>MATCHES PLAYED</color>    <b>{d.matchesPlayed}</b>\n" +
                    $"<color=#98A2B3>ELIMINATIONS</color>    <b>{d.localKills}</b>\n" +
                    $"<color=#98A2B3>DEATHS</color>    <b>{d.localDeaths}</b>\n" +
                    $"<color=#98A2B3>K / D</color>    <b>{kd:0.00}</b>\n\n" +
                    $"<color=#98A2B3>AGENTS</color>    <b>{GameIds.Agents.All.Length} / {GameIds.Agents.All.Length}</b>\n" +
                    $"<color=#98A2B3>WEAPONS</color>    <b>{gunCount} / {gunCount}</b>\n" +
                    $"<color=#98A2B3>MAPS</color>    <b>{GameIds.Maps.All.Length} / {GameIds.Maps.All.Length}</b>";
            }
            if (_inventoryAgentText != null && _config != null && _flow != null)
            {
                var a = _config.GetAgent(_flow.PendingAgentId);
                if (a != null)
                {
                    bool ct = a.team == TeamId.CT;
                    string teamCol = ct ? "#7FB8FF" : "#F5A05E";
                    _inventoryAgentText.text =
                        $"<size=22><b>{a.DisplayName.ToUpperInvariant()}</b></size>\n" +
                        $"<color={teamCol}><b>{(ct ? "COUNTER-TERRORIST" : "TERRORIST")}</b></color>\n\n" +
                        $"{a.description}\n\n" +
                        "<color=#98A2B3><size=12>Rigged GLB model with a procedural animation set.</size></color>";
                }
            }
        }

        // ================================================================== LOADOUT
        private void BuildLoadoutPanel()
        {
            var root = CreateTabPanel(1, "LOADOUT", "PRIMARY  ·  SECONDARY  ·  MELEE  —  TAP A WEAPON TO EQUIP");
            float y = 100f;
            y = BuildWeaponSection(root, "PRIMARY", "Rifles, SMGs and sniper rifles", PrimaryIds, 4, 28f, y, 257f, 132f, _primaryCardFx, SelectPrimary);
            y += 10f;
            y = BuildWeaponSection(root, "SECONDARY", "Sidearms", SecondaryIds, 4, 28f, y, 257f, 132f, _secondaryCardFx, SelectSecondary);
            y += 10f;
            y = BuildWeaponSection(root, "MELEE", "Close-quarters blades", MeleeIds, 4, 28f, y, 257f, 132f, _meleeCardFx, SelectMelee);
            var foot = UiKit.AddText(root, "Foot", "Loadout is saved automatically and used in every match.  The equipped primary is shown on the 3D preview stage.", 12, UiKit.TextDim, TextAnchor.MiddleLeft);
            UiKit.TL(foot.rectTransform, 30f, y + 10f, 1040f, 22f);
        }

        private float BuildWeaponSection(RectTransform root, string title, string subtitle, string[] ids, int cols,
            float x0, float y, float w, float h, List<KeyValuePair<string, UiButtonFx>> list, Action<string> onPick)
        {
            var t = UiKit.AddText(root, "Section_" + title, title, 16, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(t.rectTransform, x0 + 2f, y, 220f, 22f);
            var s = UiKit.AddText(root, "SectionSub_" + title, subtitle, 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Normal);
            UiKit.TL(s.rectTransform, x0 + 220f, y + 3f, 832f, 20f);

            float gy = y + 24f;
            for (int i = 0; i < ids.Length; i++)
            {
                var wd = _config != null ? _config.GetWeapon(ids[i]) : null;
                if (wd == null) continue;
                int col = i % cols, row = i / cols;
                BuildWeaponCard(root, wd, x0 + col * (w + 8f), gy + row * (h + 8f), w, h, list, onPick);
            }
            int rows = Mathf.Max(1, Mathf.CeilToInt(ids.Length / (float)cols));
            return gy + rows * h + (rows - 1) * 8f;
        }

        private void BuildWeaponCard(RectTransform root, WeaponData wd, float x, float y, float w, float h,
            List<KeyValuePair<string, UiButtonFx>> list, Action<string> onPick)
        {
            var card = UiKit.AddRect(root, "WeaponCard_" + wd.id);
            UiKit.TL(card, x, y, w, h);
            var bg = card.gameObject.AddComponent<Image>();
            bg.sprite = UiKit.Round(10);
            bg.type = Image.Type.Sliced;
            bg.color = new Color(1f, 1f, 1f, 0.05f);
            bg.raycastTarget = true;
            var btn = card.gameObject.AddComponent<Button>();
            btn.targetGraphic = bg;
            btn.transition = Selectable.Transition.None;
            var nav = btn.navigation; nav.mode = Navigation.Mode.None; btn.navigation = nav;
            string captured = wd.id;
            btn.onClick.AddListener(() => onPick(captured));
            var fx = card.gameObject.AddComponent<UiButtonFx>();
            fx.bg = bg;
            fx.normalColor = new Color(1f, 1f, 1f, 0.05f);
            fx.hoverColor = new Color(1f, 1f, 1f, 0.14f);
            fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.42f);
            fx.selectedColor = new Color(0.96f, 0.76f, 0.33f, 0.22f);
            fx.hoverScale = 1.025f;
            list.Add(new KeyValuePair<string, UiButtonFx>(wd.id, fx));

            var tex = UiKit.LoadTexture("UI/Previews/Weapons/" + wd.id);
            var thumb = UiKit.AddRaw(card, "Thumb", tex);
            UiKit.TL(thumb.rectTransform, 10f, 10f, 94f, 56f);
            thumb.color = tex != null ? Color.white : new Color(0.15f, 0.17f, 0.2f, 1f);
            UiKit.FitUV(thumb, 94f / 56f);

            var nameT = UiKit.AddText(card, "Name", wd.DisplayName.ToUpperInvariant(), 16, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(nameT.rectTransform, 112f, 10f, w - 120f, 24f);
            var cls = UiKit.AddText(card, "Class", wd.weaponClass.ToString().ToUpperInvariant(), 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(cls.rectTransform, 112f, 34f, w - 120f, 18f);
            var fire = UiKit.AddText(card, "FireMode", wd.fireMode.ToString().ToUpperInvariant(), 11, UiKit.TextDim, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(fire.rectTransform, 112f, 52f, w - 120f, 18f);

            var stats = UiKit.AddText(card, "Stats", $"DMG {wd.damage:0.#}  ·  {wd.fireRate:0} RPM  ·  MAG {wd.magazineSize}", 12, new Color(0.82f, 0.86f, 0.92f, 1f), TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(stats.rectTransform, 10f, 76f, w - 20f, 20f);
            var stats2 = UiKit.AddText(card, "Stats2", $"HIP {wd.hipSpread:0.0}°  ·  ADS {wd.adsSpread:0.0}°  ·  RANGE {wd.range:0} m", 11, UiKit.TextDim, TextAnchor.MiddleLeft, FontStyle.Normal);
            UiKit.TL(stats2.rectTransform, 10f, 98f, w - 20f, 20f);
        }

        // ================================================================== STORE
        private void BuildStorePanel()
        {
            var root = CreateTabPanel(3, "STORE", "OFFLINE BUILD  ·  ALL CONTENT UNLOCKED FOR TESTING  ·  NO REAL-MONEY PURCHASES");

            // Featured Armory Pass card (left)
            var pass = UiKit.AddPanel(root, "PassCard", new Color(0.96f, 0.76f, 0.33f, 0.12f), 14);
            UiKit.TL(pass.rectTransform, 28f, 106f, 504f, 306f);
            var accent = UiKit.AddImage(pass.transform, "Accent", UiKit.Round(3), UiKit.Gold);
            UiKit.TL(accent.rectTransform, 0f, 16f, 4f, 274f);
            var pTag = UiKit.AddText(pass.transform, "Tag", "ARMORY PASS  ·  SEASON 01", 13, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(pTag.rectTransform, 26f, 18f, 300f, 20f);
            var pTitle = UiKit.AddText(pass.transform, "Title", "DUST & MIRAGE", 38, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(pTitle.rectTransform, 24f, 40f, 440f, 50f);
            var pDesc = UiKit.AddText(pass.transform, "Desc",
                "Season 01 celebrates the two new arenas: Sandstone and Mirage. Every reward tier on the free track is unlocked in this offline build so you can try all agents, weapons and maps right away.",
                14, new Color(0.82f, 0.86f, 0.92f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            pDesc.lineSpacing = 1.15f;
            UiKit.TL(pDesc.rectTransform, 26f, 102f, 452f, 86f);

            var xpLbl = UiKit.AddText(pass.transform, "Xp", "2,450 / 5,000 XP", 13, UiKit.TextDim, TextAnchor.MiddleLeft);
            UiKit.TL(xpLbl.rectTransform, 26f, 208f, 200f, 18f);
            var lvl = UiKit.AddText(pass.transform, "Lvl", "LVL 12", 14, Color.white, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TL(lvl.rectTransform, 330f, 208f, 148f, 18f);
            var barBg = UiKit.AddImage(pass.transform, "XpBg", UiKit.Round(4), new Color(1f, 1f, 1f, 0.14f));
            UiKit.TL(barBg.rectTransform, 26f, 232f, 452f, 8f);
            var barFill = UiKit.AddImage(barBg.transform, "XpFill", UiKit.Round(4), UiKit.Gold);
            UiKit.Place(barFill.rectTransform, 0f, 0.5f, 0f, 0.5f, 0f, 0f, 221f, 8f);

            var claim = UiKit.AddButton(pass.transform, "Claim", "CLAIM REWARDS", 17, () => { OnTabClicked(2); SetStatus("Offline build: every reward is already unlocked — choose any map, agent or weapon."); });
            UiKit.TL(claim.GetComponent<RectTransform>(), 26f, 254f, 220f, 40f);
            UiKit.StyleButton(claim,
                new Color(0.96f, 0.76f, 0.33f, 0.96f), new Color(1f, 0.86f, 0.50f, 1f), new Color(0.85f, 0.66f, 0.28f, 1f), UiKit.Gold,
                new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.03f);
            var free = UiKit.AddText(pass.transform, "FreeTrack", "FREE TRACK  ·  ALL TIERS UNLOCKED", 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TL(free.rectTransform, 258f, 264f, 220f, 20f);

            // 2x2 store cards on the right
            MakeStoreCard(root, "STARTER PACK", "All 10 agents and 19 weapons are unlocked for offline testing.", "OWNED  ·  FREE", 548f, 106f, 260f, 148f);
            MakeStoreCard(root, "NEW MAPS BUNDLE", "Sandstone and Mirage are installed and playable in the map selector.", "OWNED  ·  NEW", 816f, 106f, 260f, 148f);
            MakeStoreCard(root, "GOLD FINISH", "Cosmetic presentation showcase — no real-money checkout exists in this build.", "OWNED  ·  FREE", 548f, 264f, 260f, 148f);
            MakeStoreCard(root, "ROSTER THEME", "Dark desert UI theme matched to the IronFront main menu art direction.", "OWNED  ·  FREE", 816f, 264f, 260f, 148f);

            // map rotation list
            var mapCard = UiKit.AddPanel(root, "MapRotation", new Color(1f, 1f, 1f, 0.04f), 12);
            UiKit.TL(mapCard.rectTransform, 28f, 428f, 1052f, 372f);
            var mTitle = UiKit.AddText(mapCard.transform, "Title", "MAP ROTATION", 16, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(mTitle.rectTransform, 20f, 12f, 240f, 22f);
            var mSub = UiKit.AddText(mapCard.transform, "Sub", GameIds.Maps.All.Length + " ORIGINAL MAPS  ·  ALL PLAYABLE OFFLINE", 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TR(mSub.rectTransform, -20f, 14f, 420f, 18f);

            for (int i = 0; i < GameIds.Maps.All.Length; i++)
            {
                string mapId = GameIds.Maps.All[i];
                var map = _config != null ? _config.GetMap(mapId) : null;
                if (map == null) continue;
                int col = i % 2, row = i / 2;
                float rx = 18f + col * 512f;
                float ry = 44f + row * 62f;
                var rowRt = UiKit.AddPanel(mapCard.transform, "MapRow_" + mapId, new Color(1f, 1f, 1f, 0.045f), 9);
                UiKit.TL(rowRt.rectTransform, rx, ry, 502f, 54f);
                var n = UiKit.AddText(rowRt.transform, "Name", map.DisplayName.ToUpperInvariant(), 15, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(n.rectTransform, 14f, 7f, 220f, 22f);
                var meta = UiKit.AddText(rowRt.transform, "Meta", "PLAYABLE  ·  " + (map.supportsBombMode ? "BOMB / DEFUSAL" : "ARENA") + "  ·  60 × 52 M", 10, UiKit.TextDim, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(meta.rectTransform, 14f, 28f, 330f, 18f);
                var pick = UiKit.AddButton(rowRt.transform, "Pick", "SELECT", 12, () => { SelectMap(mapId); OnTabClicked(2); });
                UiKit.TR(pick.GetComponent<RectTransform>(), -10f, 11f, 82f, 32f);
            }
        }

        private void MakeStoreCard(RectTransform root, string title, string desc, string price, float x, float y, float w, float h)
        {
            var card = UiKit.AddPanel(root, "Store_" + title, new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(card.rectTransform, x, y, w, h);
            var tag = UiKit.AddText(card.transform, "Price", price, 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(tag.rectTransform, 16f, 10f, w - 32f, 18f);
            var t = UiKit.AddText(card.transform, "Title", title, 18, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(t.rectTransform, 16f, 26f, w - 32f, 26f);
            var d = UiKit.AddText(card.transform, "Desc", desc, 11, UiKit.TextDim, TextAnchor.UpperLeft, FontStyle.Normal, true);
            d.lineSpacing = 1.05f;
            UiKit.TL(d.rectTransform, 16f, 54f, w - 32f, 52f);
            var btn = UiKit.AddButton(card.transform, "Owned", "OWNED", 12, () => SetStatus("Offline build: everything is already unlocked — no purchases are processed."));
            UiKit.TL(btn.GetComponent<RectTransform>(), 16f, h - 36f, 104f, 28f);
            UiKit.StyleButton(btn,
                new Color(0.36f, 0.86f, 0.48f, 0.20f), new Color(0.36f, 0.86f, 0.48f, 0.34f), new Color(0.36f, 0.86f, 0.48f, 0.34f), new Color(0.36f, 0.86f, 0.48f, 0.30f),
                new Color(0.72f, 0.95f, 0.78f, 1f), Color.white, new Color(0.72f, 0.95f, 0.78f, 1f), 1.02f);
        }

        // ================================================================== NEWS
        private void BuildNewsPanel()
        {
            var root = CreateTabPanel(4, "NEWS", "PATCH NOTES  ·  v0.1.0  ·  OFFLINE PREVIEW BUILD");
            string[][] items =
            {
                new[] { "NEW MAPS", "SANDSTONE & MIRAGE", "Two original competitive arenas headline the map pool: Sandstone, a sun-baked desert town with twin attack routes and a market mid, and Mirage, dense Middle-Eastern city blocks around a central plaza with A and B sites and flanking alleys." },
                new[] { "MAIN MENU", "REBUILT 3D LOBBY", "New CS2-style layout: top navigation, Armory Pass and New & Popular cards, a live 3D operator holding your equipped primary, a local roster panel and a full mode, map and agent PLAY dock." },
                new[] { "GAMEPLAY", "TOUCH CONTROLS & BOTS", "Reworked joystick, fire and look handling so touches are never dropped while dragging. Local bot squads now spawn in every mode, with hit feedback, pause menu with quick settings and end-of-match results." },
                new[] { "STATUS", "HONEST BUILD NOTES", "This is an offline preview: matches are played locally against bots. Online multiplayer, a real friends network, purchases and account sync are not implemented yet and are clearly labelled in the UI." },
            };
            float y = 104f;
            for (int i = 0; i < items.Length; i++)
            {
                var card = UiKit.AddPanel(root, "News_" + i, new Color(1f, 1f, 1f, 0.045f), 12);
                UiKit.TL(card.rectTransform, 28f, y, 680f, 138f);
                var accent = UiKit.AddImage(card.transform, "Accent", UiKit.Round(3), UiKit.Gold);
                UiKit.TL(accent.rectTransform, 0f, 14f, 4f, 110f);
                var tag = UiKit.AddText(card.transform, "Tag", items[i][0], 11, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(tag.rectTransform, 22f, 12f, 300f, 18f);
                var title = UiKit.AddText(card.transform, "Title", items[i][1], 21, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
                UiKit.TL(title.rectTransform, 22f, 30f, 620f, 28f);
                var body = UiKit.AddText(card.transform, "Body", items[i][2], 14, new Color(0.80f, 0.84f, 0.90f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
                body.lineSpacing = 1.12f;
                UiKit.TL(body.rectTransform, 22f, 62f, 634f, 68f);
                y += 148f;
            }

            var info = UiKit.AddPanel(root, "BuildInfo", new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(info.rectTransform, 724f, 104f, 356f, 462f);
            var iTitle = UiKit.AddText(info.transform, "Title", "BUILD INFO", 13, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(iTitle.rectTransform, 18f, 12f, 240f, 18f);
            string infoBody =
                "<color=#98A2B3>VERSION</color>    <b>0.1.0</b>\n" +
                "<color=#98A2B3>ENGINE</color>    <b>Unity 2022.3 LTS</b>\n" +
                "<color=#98A2B3>PACKAGE</color>    <b>com.ironfront.mobile</b>\n" +
                "<color=#98A2B3>MAPS</color>    <b>10 original arenas</b>\n" +
                "<color=#98A2B3>MODES</color>    <b>6 local modes</b>\n" +
                "<color=#98A2B3>AGENTS</color>    <b>10</b>\n" +
                "<color=#98A2B3>WEAPONS</color>    <b>19 + grenades</b>\n" +
                "<color=#98A2B3>INPUT</color>    <b>Touch + mouse/keyboard</b>\n\n" +
                "<color=#F5C254><b>OFFLINE PREVIEW</b></color>\n" +
                "Every model, map, texture, sound and UI element in this build is generated from original project sources. No assets were taken from other games.\n\n" +
                "Online play and purchases are not implemented.";
            var iBody = UiKit.AddText(info.transform, "Body", infoBody, 13, new Color(0.86f, 0.89f, 0.93f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            iBody.lineSpacing = 1.22f;
            UiKit.TL(iBody.rectTransform, 18f, 40f, 320f, 408f);

            var sel = UiKit.AddPanel(root, "NowSelected", new Color(1f, 1f, 1f, 0.045f), 12);
            UiKit.TL(sel.rectTransform, 724f, 580f, 356f, 132f);
            var sTitle = UiKit.AddText(sel.transform, "Title", "CURRENT SELECTION", 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(sTitle.rectTransform, 18f, 12f, 240f, 18f);
            _newsSelectionText = UiKit.AddText(sel.transform, "Body", "", 14, new Color(0.86f, 0.89f, 0.93f, 1f), TextAnchor.UpperLeft, FontStyle.Normal, true);
            _newsSelectionText.lineSpacing = 1.2f;
            UiKit.TL(_newsSelectionText.rectTransform, 18f, 40f, 320f, 82f);
        }

        private Text _newsSelectionText;
        private RectTransform _settingsBody;

        // ================================================================== SETTINGS MODAL
        private void BuildSettingsOverlay()
        {
            var root = UiKit.AddRect(_uiRoot, "SettingsOverlay");
            UiKit.Stretch(root);
            _settingsOverlay = root.gameObject;

            var dim = UiKit.AddImage(root, "Dim", UiKit.White, new Color(0.015f, 0.02f, 0.03f, 0.84f), true);
            UiKit.Stretch(dim.rectTransform);

            var body = UiKit.AddPanel(root, "Body", new Color(0.065f, 0.075f, 0.095f, 0.99f), 18, true);
            body.sprite = UiKit.Round(18);
            body.type = Image.Type.Sliced;
            UiKit.Center(body.rectTransform, 0f, 0f, 960f, 820f);
            _settingsBody = body.rectTransform;
            var anim = root.gameObject.AddComponent<UiPanelAnimator>();
            anim.body = _settingsBody;
            anim.slide = 22f;
            anim.duration = 0.2f;

            var title = UiKit.WithShadow(UiKit.AddText(body.transform, "Title", "SETTINGS", 36, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold));
            UiKit.TC(title.rectTransform, 0f, 16f, 500f, 44f);
            var sub = UiKit.AddText(body.transform, "Sub", "Changes apply immediately and are saved on this device.", 13, UiKit.TextDim, TextAnchor.MiddleCenter);
            UiKit.TC(sub.rectTransform, 0f, 60f, 700f, 20f);
            var line = UiKit.AddImage(body.transform, "Line", UiKit.White, new Color(1f, 1f, 1f, 0.10f));
            UiKit.TL(line.rectTransform, 40f, 88f, 880f, 1f);

            SettingsSection("DISPLAY", 100f);
            // quality
            var rQ = SettingsRow("QUALITY", 124f);
            string[] qNames = { "LOW", "MED", "HIGH", "ULTRA" };
            _menuQualityFx.Clear();
            for (int i = 0; i < qNames.Length; i++)
            {
                int idx = i;
                var b = MakeOptionButton(rQ, qNames[i], 236f + i * 92f, 2f, 84f, 40f, () => MenuChangeQuality(idx));
                _menuQualityFx.Add(b.GetComponent<UiButtonFx>());
            }
            _menuQualityVal = UiKit.AddText(rQ, "Value", "MEDIUM", 15, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_menuQualityVal.rectTransform, 612f, 2f, 200f, 40f);

            // fps
            var rF = SettingsRow("FRAME RATE", 178f);
            int[] fpsOptions = { 30, 60, 90, 120 };
            _menuFpsFx.Clear();
            for (int i = 0; i < fpsOptions.Length; i++)
            {
                int fps = fpsOptions[i];
                var b = MakeOptionButton(rF, fps.ToString(), 236f + i * 92f, 2f, 84f, 40f, () => MenuChangeFps(fps));
                _menuFpsFx.Add(b.GetComponent<UiButtonFx>());
            }
            _menuFpsVal = UiKit.AddText(rF, "Value", "60 FPS", 15, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_menuFpsVal.rectTransform, 612f, 2f, 200f, 40f);

            SettingsSection("CONTROLS & AUDIO", 238f);
            var rL = SettingsRow("LOOK SENSITIVITY", 262f);
            _menuSensVal = MakeSettingsStepper(rL, 236f, "look", 0.05f);
            var rA = SettingsRow("ADS SENSITIVITY", 316f);
            _menuAdsVal = MakeSettingsStepper(rA, 236f, "ads", 0.05f);

            var rI = SettingsRow("INVERT Y AXIS", 370f);
            var inv = MakeOptionButton(rI, "TOGGLE", 236f, 2f, 150f, 40f, () => MenuAdjustSetting("invert", 0f));
            _menuInvertVal = UiKit.AddText(rI, "Value", "OFF", 15, Color.white, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(_menuInvertVal.rectTransform, 402f, 2f, 120f, 40f);

            var rV = SettingsRow("MASTER VOLUME", 424f);
            _menuVolVal = MakeSettingsStepper(rV, 236f, "volume", 0.1f);

            SettingsSection("SYSTEM", 484f);
            var reset = MakeOptionButton(body.transform, "RESET DEFAULTS", 58f, 512f, 220f, 42f, ResetMenuSettings);
            reset.GetComponentInChildren<Text>().text = "RESET DEFAULTS";
            var resetNote = UiKit.AddText(body.transform, "ResetNote", "Restores quality Medium, 60 FPS, 1.00 look, 0.70 ADS, invert off and 100% volume.", 12, UiKit.TextDim, TextAnchor.MiddleLeft);
            UiKit.TL(resetNote.rectTransform, 294f, 512f, 620f, 42f);

            var close = UiKit.AddButton(body.transform, "Close", "SAVE & CLOSE", 20, CloseSettings);
            UiKit.TL(close.GetComponent<RectTransform>(), 58f, 742f, 260f, 52f);
            UiKit.StyleButton(close,
                new Color(0.96f, 0.76f, 0.33f, 0.96f), new Color(1f, 0.86f, 0.50f, 1f), new Color(0.85f, 0.66f, 0.28f, 1f), UiKit.Gold,
                new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), new Color(0.06f, 0.07f, 0.09f, 1f), 1.03f);
            var closeHint = UiKit.AddText(body.transform, "CloseHint", "OFFLINE BUILD  ·  SETTINGS ARE STORED LOCALLY", 11, UiKit.TextDim, TextAnchor.MiddleRight, FontStyle.Bold);
            UiKit.TR(closeHint.rectTransform, -58f, 756f, 560f, 24f);

            _settingsOverlay.SetActive(false);
        }

        private void SettingsSection(string text, float y)
        {
            var t = UiKit.AddText(_settingsBody, "Section_" + text, text, 12, UiKit.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(t.rectTransform, 58f, y, 500f, 18f);
        }

        private RectTransform SettingsRow(string label, float y)
        {
            var row = UiKit.AddRect(_settingsBody, "Row_" + label);
            UiKit.TL(row, 58f, y, 844f, 44f);
            var lbl = UiKit.AddText(row, "Label", label, 17, new Color(0.88f, 0.91f, 0.95f, 1f), TextAnchor.MiddleLeft, FontStyle.Bold);
            UiKit.TL(lbl.rectTransform, 0f, 0f, 226f, 44f);
            return row;
        }

        private Button MakeOptionButton(Transform parent, string label, float x, float y, float w, float h, Action onClick)
        {
            var b = UiKit.AddButton(parent, "Opt_" + label, label, 15, onClick);
            UiKit.TL(b.GetComponent<RectTransform>(), x, y, w, h);
            var fx = b.GetComponent<UiButtonFx>();
            fx.normalColor = new Color(1f, 1f, 1f, 0.08f);
            fx.hoverColor = new Color(1f, 1f, 1f, 0.20f);
            fx.pressedColor = new Color(0.96f, 0.76f, 0.33f, 0.55f);
            fx.selectedColor = new Color(0.96f, 0.76f, 0.33f, 0.95f);
            fx.textNormal = new Color(0.86f, 0.89f, 0.93f, 1f);
            fx.textHover = Color.white;
            fx.textSelected = new Color(0.06f, 0.07f, 0.09f, 1f);
            fx.hoverScale = 1.04f;
            return b;
        }

        private Text MakeSettingsStepper(Transform row, float x, string key, float step)
        {
            var minus = MakeOptionButton(row, "-", x, 2f, 44f, 40f, () => MenuAdjustSetting(key, -step));
            minus.GetComponentInChildren<Text>().fontSize = 22;
            var val = UiKit.AddText(row, "Value", "", 16, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
            UiKit.TL(val.rectTransform, x + 50f, 2f, 96f, 40f);
            var plus = MakeOptionButton(row, "+", x + 152f, 2f, 44f, 40f, () => MenuAdjustSetting(key, step));
            plus.GetComponentInChildren<Text>().fontSize = 22;
            return val;
        }

        private void OpenSettings()
        {
            if (_settingsOverlay == null) return;
            RefreshMenuSettingsUi();
            _settingsOverlay.SetActive(true);
            if (_audio != null) _audio.PlayUiOpen(0.6f);
        }

        private void CloseSettings()
        {
            if (_save != null) _save.Save();
            if (_settingsOverlay != null) _settingsOverlay.SetActive(false);
            if (_audio != null) _audio.PlayUiClick(0.7f);
        }

        private void MenuChangeQuality(int preset)
        {
            if (_settings != null) _settings.SetQualityPreset(preset);
            RefreshMenuSettingsUi();
            SetStatus("Graphics quality: " + SettingsService.QualityNames[Mathf.Clamp(preset, 0, 3)]);
        }

        private void MenuChangeFps(int fps)
        {
            if (_settings != null) _settings.SetFps(fps);
            RefreshMenuSettingsUi();
            SetStatus("Frame rate cap: " + fps + " FPS");
        }

        private void MenuAdjustSetting(string key, float delta)
        {
            if (_save == null) return;
            var s = _save.Data.settings;
            switch (key)
            {
                case "look":
                    s.lookSensitivity = Mathf.Clamp(Mathf.Round((s.lookSensitivity + delta) * 100f) / 100f, 0.3f, 3f);
                    SetStatus("Look sensitivity: " + s.lookSensitivity.ToString("0.00"));
                    break;
                case "ads":
                    s.adsSensitivity = Mathf.Clamp(Mathf.Round((s.adsSensitivity + delta) * 100f) / 100f, 0.2f, 1.5f);
                    SetStatus("ADS sensitivity: " + s.adsSensitivity.ToString("0.00"));
                    break;
                case "volume":
                    s.masterVolume = Mathf.Clamp(Mathf.Round((s.masterVolume + delta) * 100f) / 100f, 0f, 1f);
                    SetStatus("Master volume: " + Mathf.RoundToInt(s.masterVolume * 100f) + "%");
                    break;
                case "invert":
                    s.invertY = !s.invertY;
                    SetStatus("Invert Y axis: " + (s.invertY ? "ON" : "OFF"));
                    break;
            }
            ApplyMenuSettings();
            RefreshMenuSettingsUi();
        }

        private void ResetMenuSettings()
        {
            if (_save == null) return;
            var s = _save.Data.settings;
            s.lookSensitivity = 1f;
            s.adsSensitivity = 0.7f;
            s.invertY = false;
            s.masterVolume = 1f;
            if (_settings != null)
            {
                _settings.SetQualityPreset(1);
                _settings.SetFps(60);
            }
            ApplyMenuSettings();
            RefreshMenuSettingsUi();
            SetStatus("Settings reset to defaults.");
        }

        private void ApplyMenuSettings()
        {
            if (_settings != null) _settings.ApplyAll();
            if (_audio != null && _save != null) _audio.ApplyVolumes(_save.Data.settings);
            if (_save != null) _save.Save();
        }

        private void RefreshMenuSettingsUi()
        {
            if (_save == null) return;
            var s = _save.Data.settings;
            if (_menuQualityVal != null) _menuQualityVal.text = SettingsService.QualityNames[Mathf.Clamp(s.qualityPreset, 0, 3)].ToUpperInvariant();
            if (_menuFpsVal != null) _menuFpsVal.text = s.targetFps + " FPS";
            if (_menuSensVal != null) _menuSensVal.text = s.lookSensitivity.ToString("0.00");
            if (_menuAdsVal != null) _menuAdsVal.text = s.adsSensitivity.ToString("0.00");
            if (_menuInvertVal != null) _menuInvertVal.text = s.invertY ? "ON" : "OFF";
            if (_menuVolVal != null) _menuVolVal.text = Mathf.RoundToInt(s.masterVolume * 100f) + "%";
            for (int i = 0; i < _menuQualityFx.Count; i++) _menuQualityFx[i].SetSelected(i == s.qualityPreset);
            int[] fpsOptions = { 30, 60, 90, 120 };
            for (int i = 0; i < _menuFpsFx.Count && i < fpsOptions.Length; i++) _menuFpsFx[i].SetSelected(fpsOptions[i] == s.targetFps);
        }
    }
}
