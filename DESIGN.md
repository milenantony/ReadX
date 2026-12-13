---
name: ReadX
description: An ink-blue editorial system for scanning technology news and reading article detail.
colors:
  masthead: "#1a2536"
  masthead-text: "#edf2f9"
  copper: "#edb185"
  steel: "#516784"
  ink: "#172438"
  indigo: "#334b6b"
  paper: "#d4deeb"
  ground: "#e1e6ee"
  tint: "#c7d3e2"
typography:
  display:
    fontFamily: "Instrument Serif, Georgia, serif"
    fontSize: "clamp(2.7rem, 6vw, 4.8rem)"
    fontWeight: 400
    lineHeight: 0.99
    letterSpacing: "-0.04em"
  story-title:
    fontFamily: "system-ui, sans-serif"
    fontSize: "clamp(1.05rem, 2.2vw, 1.28rem)"
    fontWeight: 650
    lineHeight: 1.35
rounded:
  tag: "0.25rem"
  panel: "0.85rem"
spacing:
  gutter: "clamp(1rem, 4vw, 2.5rem)"
---

# Design System for ReadX

## Overview

The visual system draws from the tinted glass and brushed metal in the welcome photograph. The light masthead anchors navigation, while pale surfaces group controls and steel-blue surfaces carry stories.

## Colors

Steel-blue surfaces carry cards and controls. Ink blue grounds lead stories, banners, and the footer. Copper accents the wordmark and welcome action.

## Typography

Instrument Serif gives page and article titles their editorial voice. System sans serves controls, matching results, and body copy. Article prose uses a 70-character maximum measure with 1.7 line height.

## Layout

The shared masthead and feed use a 70 rem frame. The reader uses a 61 rem frame. Story rows align attribution and headlines in two columns on wide screens and stack them at 40 rem.

## Components

- Explore groups technologies, GitHub projects, and tech blogs under the same navigation. Use title, description, and source metadata in aligned rows, with source references at the end of each detail view.
- News shows an in-app preview on readable articles. Company briefs use the reader's heading and source-reference styles.

- Search and filters share a pale bordered panel. Inputs and primary buttons have a 44 px minimum height.
- News uses a lead story on the unfiltered first page and a two-column list of paper cards that stacks on phones. Metadata precedes the headline and topic labels follow it. Bookmarks retain compact rows.
- Article summaries use a tinted inset. The publisher reference follows a divider at the end of the story.
- The welcome photograph fills the first viewport behind a transparent Material UI App Bar. The navigation links sit directly over the artwork. Other pages use a solid app bar. It uses an ImageGen rendering of a titanium and smoked-copper glass X in a dark gallery, resized to responsive WebP variants with a 3840 x 2160 export. A brief image entrance respects reduced motion. Live headlines appear immediately below.
- Account pairs two editorial photographs with a steel-blue form. The two panels stack on narrow screens.
