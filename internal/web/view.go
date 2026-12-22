package web

import (
	"cmp"
	"fmt"
	"html/template"
	"math"
	"net/url"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode"

	"github.com/oryanm/stalker/internal/model"
	"github.com/oryanm/stalker/internal/store"
)

// Sort settings, stored under the settingSort key.
const (
	settingSort  = "sort"
	sortRecent   = "recent"
	sortFollowed = "followed"
	sortTitle    = "title"
)

type sortOption struct{ Value, Label, ShortLabel string }

var sortOptions = []sortOption{
	{sortRecent, "Recent posts", "Latest"},
	{sortFollowed, "Recently followed", "Added"},
	{sortTitle, "A to Z", "A to Z"},
}

func validSort(v string) bool {
	return slices.ContainsFunc(sortOptions, func(o sortOption) bool { return o.Value == v })
}

const (
	day = 24 * time.Hour
	// activityWindow is how far back the sparkline looks.
	activityWindow = 180 * day
	// recentWindow is the sparkline's span when there were posts in it.
	recentWindow = 60 * day
	// minSparkSpan is the shortest span, however recent the oldest post.
	minSparkSpan = 7 * day
	sparkPoints  = 60
)

// minutesBetween rounds the distance between two instants to whole minutes the
// way Fraidycat does (seconds first, then half up), so ages match its labels.
func minutesBetween(t, now time.Time) int64 {
	secs := now.Unix() - t.Unix()
	if secs < 0 {
		secs = -secs
	}
	return (secs + 30) / 60
}

// timeAgo is Fraidycat's compact age label. Dates are shown in now's location.
func timeAgo(t, now time.Time) string {
	if t.IsZero() {
		return ""
	}
	switch mins := minutesBetween(t, now); {
	case mins == 0:
		return "1m"
	case mins <= 45:
		return strconv.FormatInt(mins, 10) + "m"
	case mins <= 90:
		return "1h"
	case mins <= 24*60:
		return strconv.FormatInt((mins+30)/60, 10) + "h"
	case mins <= 48*60:
		return "1d"
	case mins <= 72*60:
		return "2d"
	case mins <= 365*24*60:
		return t.In(now.Location()).Format("Jan 2")
	default:
		return t.In(now.Location()).Format("Jan 2, 2006")
	}
}

// compactAge replaces calendar dates on narrow follow rows. Shorter ages
// already fit, so those keep the regular timeAgo label.
func compactAge(t, now time.Time) string {
	mins := minutesBetween(t, now)
	days := mins / (24 * 60)
	switch {
	case t.IsZero() || mins <= 72*60:
		return ""
	case days < 14:
		return strconv.FormatInt(days, 10) + "d"
	case days < 365:
		return strconv.FormatInt(days/7, 10) + "w"
	default:
		return strconv.FormatInt(days/365, 10) + "y"
	}
}

// ageClass is the freshness colour class; the zero time (no posts) gets none.
func ageClass(t, now time.Time) string {
	if t.IsZero() {
		return ""
	}
	switch mins := minutesBetween(t, now); {
	case mins <= 3*24*60:
		return "age-h"
	case mins <= 30*24*60:
		return "age-d"
	default:
		return "age-M"
	}
}

// sparkBuckets counts posts in sparkPoints buckets spanning the last 60 days
// (recent) or, when those are empty, the last 180. The span starts no earlier
// than the day of the oldest post stored, and is at least 7 days: a feed lists
// only its latest posts (YouTube's only 15), so a busy follow's history can
// begin days ago, and the days before it are unknown, not quiet. Index 0 is
// the oldest bucket. It returns nil when there was no activity at all.
func sparkBuckets(a store.Activity, now time.Time) (counts []int, span time.Duration, recent bool) {
	age := func(t time.Time) time.Duration { return max(now.Sub(t), 0) }
	recent = slices.ContainsFunc(a.Times, func(t time.Time) bool { return age(t) < recentWindow })
	span = activityWindow
	if recent {
		span = recentWindow
	}
	if !a.Oldest.IsZero() {
		known := (age(a.Oldest)/day + 1) * day // whole days, counting the oldest post's
		span = min(span, max(known, minSparkSpan))
	}
	bucket := span / sparkPoints
	counts = make([]int, sparkPoints)
	found := false
	for _, t := range a.Times {
		i := int(age(t) / bucket)
		if i >= sparkPoints {
			continue
		}
		counts[sparkPoints-1-i]++
		found = true
	}
	if !found {
		return nil, 0, false
	}
	return counts, span, recent
}

const (
	sparkWidth  = 120
	sparkHeight = 20
	sparkPad    = 1.0 // keeps the stroke inside the view box
	sparkTop    = 2.0
)

// sparkline renders the activity graph as inline SVG. The markup is built from
// numbers and constants only, so it is safe to mark as template.HTML.
func sparkline(a store.Activity, now time.Time) template.HTML {
	counts, span, recent := sparkBuckets(a, now)
	if counts == nil {
		return ""
	}
	class, full := "spark-old", activityWindow
	if recent {
		class, full = "spark-recent", recentWindow
	}
	if span < full {
		class += " spark-short" // the history starts on the left edge
	}
	days := int(span / day)
	peak := slices.Max(counts)
	total := 0
	for _, c := range counts {
		total += c
	}

	bottom := sparkHeight - sparkPad
	step := (sparkWidth - 2*sparkPad) / float64(len(counts)-1)
	var pts strings.Builder
	for i, c := range counts {
		x := sparkPad + float64(i)*step
		y := bottom - float64(c)/float64(peak)*(bottom-sparkTop)
		if i > 0 {
			pts.WriteByte(' ')
		}
		pts.WriteString(num(x))
		pts.WriteByte(',')
		pts.WriteString(num(y))
	}

	var b strings.Builder
	fmt.Fprintf(&b, `<svg class="spark %s" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-label="posts over the last %d days">`,
		class, sparkWidth, sparkHeight, sparkWidth, sparkHeight, days)
	noun := "posts"
	if total == 1 {
		noun = "post"
	}
	fmt.Fprintf(&b, `<title>%d %s in the last %d days</title>`, total, noun, days)
	fmt.Fprintf(&b, `<polygon points="%s,%s %s %s,%s"/>`,
		num(sparkPad), num(bottom), pts.String(), num(sparkWidth-sparkPad), num(bottom))
	fmt.Fprintf(&b, `<polyline points="%s"/>`, pts.String())
	b.WriteString(`</svg>`)
	return template.HTML(b.String())
}

// num formats a coordinate with at most two decimals.
func num(f float64) string {
	return strconv.FormatFloat(math.Round(f*100)/100, 'f', -1, 64)
}

// tierOf snaps a stored importance to a defined tier.
func tierOf(f model.Follow) model.Importance {
	return model.NormalizeImportance(int(f.Importance))
}

// parseTier accepts only the exact importance values of model.Tiers.
func parseTier(s string) (model.Importance, bool) {
	n, err := strconv.Atoi(strings.TrimSpace(s))
	if err != nil {
		return 0, false
	}
	for _, t := range model.Tiers {
		if int(t.Importance) == n {
			return t.Importance, true
		}
	}
	return 0, false
}

// parseTags splits on commas and whitespace; emoji sequences survive because
// joiners and variation selectors are neither.
func parseTags(s string) []string {
	return strings.FieldsFunc(s, func(r rune) bool { return r == ',' || unicode.IsSpace(r) })
}

// row is one follow as listed, also the data of the SSE summary fragment.
type row struct {
	Follow   model.Follow
	Posts    []model.Post // newest first
	Activity store.Activity
	Fetching bool
	Now      time.Time
}

// LastPost is the newest post time, zero when the follow has no posts.
func (r row) LastPost() time.Time {
	t := r.Follow.LastPostAt
	if len(r.Posts) > 0 && r.Posts[0].PublishedAt.After(t) {
		t = r.Posts[0].PublishedAt
	}
	return t
}

// Link is the title link: the site, else the feed, else nothing.
func (r row) Link() string { return cmp.Or(safeURL(r.Follow.URL), safeURL(r.Follow.FeedURL)) }

// Icon is the follow's picture over https, the only scheme the CSP lets images
// load from besides our own; empty when it has none.
func (r row) Icon() string {
	u, err := parseHTTPURL(r.Follow.Icon())
	if err != nil {
		return ""
	}
	u.Scheme = "https"
	return u.String()
}

// Initial stands in for a missing icon: the title's first letter or digit.
func (r row) Initial() string {
	for _, c := range r.Follow.DisplayTitle() {
		if unicode.IsLetter(c) || unicode.IsNumber(c) {
			return string(unicode.ToUpper(c))
		}
	}
	return ""
}

// postView is a post with the time its age is measured against.
type postView struct {
	model.Post
	Now time.Time
}

func withNow(p model.Post, now time.Time) postView { return postView{p, now} }

func (p postView) Link() string         { return safeURL(p.URL) }
func (p postView) DisplayTitle() string { return cmp.Or(strings.TrimSpace(p.Title), "Untitled") }

// tierSelectData feeds the "tierselect" template.
type tierSelectData struct {
	ID        string
	Selected  model.Importance
	Intervals []tierInterval
}

func tierSelect(id string, selected model.Importance, intervals []tierInterval) tierSelectData {
	return tierSelectData{id, selected, intervals}
}

// errorGrace is how long a follow must keep failing before its row shows a
// warning, so a feed that is down for a few hours (YouTube's feeds return
// false 404s at times) raises no alarm.
const errorGrace = 24 * time.Hour

// shownError is the row's warning text: empty until the follow has been
// failing for errorGrace, except for a follow that has never had a post,
// whose feed may simply be wrong.
func shownError(f model.Follow, now time.Time) string {
	if f.LastError == "" || !f.LastPostAt.IsZero() && now.Sub(f.FailingSince) < errorGrace {
		return ""
	}
	return errorSummary(f)
}

// errorSummary is the error marker's tooltip text.
func errorSummary(f model.Follow) string {
	if f.LastError == "" {
		return ""
	}
	if f.ErrorCount > 1 {
		return fmt.Sprintf("Last %d fetches failed: %s", f.ErrorCount, f.LastError)
	}
	return "Last fetch failed: " + f.LastError
}

// sortRows orders rows by the sort setting; ties fall back to title, then id.
func sortRows(rows []row, by string) {
	slices.SortStableFunc(rows, func(a, b row) int {
		var c int
		switch by {
		case sortFollowed:
			c = b.Follow.CreatedAt.Compare(a.Follow.CreatedAt)
		case sortTitle:
			// titles are the primary key here; the tie-breaks below handle equal ones
		default:
			c = b.LastPost().Compare(a.LastPost())
		}
		if c != 0 {
			return c
		}
		if c := compareTitles(a.Follow, b.Follow); c != 0 {
			return c
		}
		return cmp.Compare(a.Follow.ID, b.Follow.ID)
	})
}

func compareTitles(a, b model.Follow) int {
	return strings.Compare(strings.ToLower(a.DisplayTitle()), strings.ToLower(b.DisplayTitle()))
}

// tagTab is one tag in the header.
type tagTab struct {
	Tag      string
	AgeClass string // freshness of the newest post among the tag's Realtime follows
	Count    int
	Active   bool
}

// buildTagTabs lists HomeTag first, then every other tag sorted.
func buildTagTabs(follows []model.Follow, current string, now time.Time) []tagTab {
	newest := map[string]time.Time{model.HomeTag: {}}
	counts := map[string]int{}
	for _, f := range follows {
		for _, tag := range f.DisplayTags() {
			counts[tag]++
			t, seen := newest[tag]
			if !seen {
				newest[tag] = time.Time{}
			}
			if tierOf(f) == model.Realtime && f.LastPostAt.After(t) {
				newest[tag] = f.LastPostAt
			}
		}
	}
	tags := make([]string, 0, len(newest))
	for tag := range newest {
		if tag != model.HomeTag {
			tags = append(tags, tag)
		}
	}
	slices.Sort(tags)
	tags = slices.Insert(tags, 0, model.HomeTag)

	tabs := make([]tagTab, len(tags))
	for i, tag := range tags {
		tabs[i] = tagTab{Tag: tag, AgeClass: ageClass(newest[tag], now), Count: counts[tag], Active: tag == current}
	}
	return tabs
}

// defaultTag is HomeTag unless it is empty while other tags have follows.
func defaultTag(follows []model.Follow) string {
	first := ""
	for _, f := range follows {
		for _, tag := range f.DisplayTags() {
			if tag == model.HomeTag {
				return model.HomeTag
			}
			if first == "" || tag < first {
				first = tag
			}
		}
	}
	return cmp.Or(first, model.HomeTag)
}

// followsInTag returns the follows listed under tag.
func followsInTag(follows []model.Follow, tag string) []model.Follow {
	var out []model.Follow
	for _, f := range follows {
		if slices.Contains(f.DisplayTags(), tag) {
			out = append(out, f)
		}
	}
	return out
}

// tierTab is one importance tab within a tag.
type tierTab struct {
	Tier   model.Tier
	Count  int
	Active bool
}

// buildTierTabs shows every tier, so the knob always has all its positions; unused ones are grayed out.
func buildTierTabs(inTag []model.Follow, current model.Importance) []tierTab {
	counts := map[model.Importance]int{}
	for _, f := range inTag {
		counts[tierOf(f)]++
	}
	tabs := make([]tierTab, len(model.Tiers))
	for i, t := range model.Tiers {
		tabs[i] = tierTab{Tier: t, Count: counts[t.Importance], Active: t.Importance == current}
	}
	return tabs
}

// defaultTier is the most important tier present, Realtime when there is none.
func defaultTier(inTag []model.Follow) model.Importance {
	for _, t := range model.Tiers {
		for _, f := range inTag {
			if tierOf(f) == t.Importance {
				return t.Importance
			}
		}
	}
	return model.Realtime
}

// homeURL links to a tag, and to a tier within it when tier is non-nil.
func homeURL(tag string, tier *model.Importance) string {
	v := url.Values{}
	if tag != "" {
		v.Set("tag", tag)
	}
	if tier != nil {
		v.Set("tier", strconv.Itoa(int(*tier)))
	}
	if len(v) == 0 {
		return "/"
	}
	return "/?" + v.Encode()
}

// followLocation is where a follow is listed: its first tag and its tier.
func followLocation(f model.Follow) string {
	tier := tierOf(f)
	loc := homeURL(f.DisplayTags()[0], &tier)
	if f.ID != 0 {
		loc += "#follow-" + strconv.FormatInt(f.ID, 10)
	}
	return loc
}

// addURL prefills the add form with the tag and tier being viewed.
func addURL(tag string, tier *model.Importance) string {
	v := url.Values{}
	if tag != "" && tag != model.HomeTag {
		v.Set("tag", tag)
	}
	if tier != nil {
		v.Set("tier", strconv.Itoa(int(*tier)))
	}
	if len(v) == 0 {
		return "/add"
	}
	return "/add?" + v.Encode()
}

// safeURL returns raw when it is an absolute http(s) URL, else "", so feed
// data can never produce javascript: or data: links.
func safeURL(raw string) string {
	u, err := parseHTTPURL(raw)
	if err != nil {
		return ""
	}
	return u.String()
}

func parseHTTPURL(raw string) (*url.URL, error) {
	raw = strings.TrimSpace(raw)
	if raw == "" {
		return nil, errEmptyURL
	}
	if len(raw) > maxURLLen {
		return nil, errLongURL
	}
	u, err := url.Parse(raw)
	if err != nil {
		return nil, errBadURL
	}
	if s := strings.ToLower(u.Scheme); (s != "http" && s != "https") || u.Host == "" {
		return nil, errBadURL
	}
	return u, nil
}

// dialSpan is the oldest age the tuning dial shows; older posts sit at its left end.
const dialSpan = 365 * day

// dialX places an age on the dial's 0 to 1000 scale: a year ago on the left,
// now on the right, logarithmic so the last hours and days get room.
func dialX(age time.Duration) float64 {
	h := max(age.Hours(), 0)
	u := math.Log1p(h) / math.Log1p(dialSpan.Hours())
	return 1000 * (1 - min(u, 1))
}

// dialSpike starts the dial's drawing with the shape that every station uses: a taper
// with a bright core and light spilling from its foot. The spill is part of the shape
// because Safari ignores CSS filters inside an SVG.
const dialSpike = `<svg class="stations" aria-hidden="true">` +
	`<radialGradient id="spill-fade" cx=".5" cy="1" r=".5" gradientTransform="matrix(1 0 0 2 0 -1)">` +
	`<stop stop-color="#fff" stop-opacity=".6"/><stop offset=".12" stop-color="#fff" stop-opacity=".36"/><stop offset=".3" stop-color="#fff" stop-opacity=".15"/>` +
	`<stop offset=".6" stop-color="#fff" stop-opacity=".035"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>` +
	`<symbol id="spike" viewBox="0 0 10 100" preserveAspectRatio="none" overflow="visible">` +
	`<mask id="spill" maskUnits="userSpaceOnUse" x="-25" y="-10" width="60" height="112"><path fill="url(#spill-fade)" d="M-25-10h60v112h-60Z"/></mask>` +
	`<path class="spill" mask="url(#spill)" d="M-25-10h60v112h-60Z"/>` +
	`<path d="M4.4 1Q5-1 5.6 1L6.8 100H3.2Z"/><path class="core" d="M4.9 14H5.1L6 100H4Z"/></symbol>`

// dial renders the tuning dial's stations: one glowing spike per follow at the
// age of its latest post, taller and wider for busier follows. Built from numbers
// and constant class names only, so it is safe to mark as template.HTML.
func dial(rows []row) template.HTML {
	peak := 1
	for _, r := range rows {
		peak = max(peak, len(r.Activity.Times))
	}
	var b strings.Builder
	b.WriteString(dialSpike)
	for _, r := range rows {
		last := r.LastPost()
		if last.IsZero() {
			continue
		}
		busy := math.Sqrt(float64(len(r.Activity.Times)) / float64(peak))
		height := 30 + 62*busy
		width := 5 + 4*busy
		fmt.Fprintf(&b, `<use class="station %s" data-follow="%d" href="#spike" x="%s%%" y="%s%%" width="%s" height="%s%%" transform="translate(-%s)"/>`,
			ageClass(last, r.Now), r.Follow.ID, num(dialX(r.Now.Sub(last))/10), num(100-height), num(width), num(height), num(width/2))
	}
	b.WriteString(`</svg>`)
	return template.HTML(b.String())
}
