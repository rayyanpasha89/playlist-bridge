"""A blinded study session has no access to demo controls, telemetry or exports."""

import os
import sqlite3

import streamlit as st

from deployment.study import deck, design, results


def show(mode):
    try:
        render(mode)
    except (ValueError, KeyError, OSError, sqlite3.Error, IndexError, TypeError):
        st.error("This session is unavailable. Please ask the facilitator for help.")


def render(mode):
    preview = mode == "preview"
    if not preview and (mode != "collect" or os.getenv("PB_STUDY_APPROVED") != "yes"):
        st.error("Collection is disabled.")
        return
    data, stamp = design.verified(deck.DECK)
    if preview:
        st.info("Rehearsal only. No responses are stored.")
    if "study_person" not in st.session_state:
        st.header("Compare two ways to connect songs")
        st.markdown(
            "You can compare up to ten pairs of playlists. Each pair has the same opening and destination. The sources of the middle songs are hidden. Listening time depends on how much of each song you play."
        )
        st.markdown(
            "Taking part is voluntary. Skip any comparison or stop at any time. Submitted answers remain on this device for the capstone review under a random code. No names or contact details are collected. Only group summaries will be reported. Anonymous submissions cannot be retrieved by name."
        )
        st.caption(
            "Only rate music you can judge. If previews are unavailable, use a licensed player you already have or judge from the song information. Tell us which you used."
        )
        accept = st.checkbox("I understand and agree to take part", key="consent")
        if st.button("Start comparisons", disabled=not accept, key="begin") and accept:
            st.session_state.study_person = (
                ("preview", 0, stamp) if preview else results.enroll(results.DB, stamp)
            )
            st.session_state.study_pos = 0
            st.rerun()
        return
    person = st.session_state.study_person
    pos = st.session_state.study_pos
    if person[2] != stamp:
        st.error("The study has changed. Stop and ask the facilitator for help.")
        return
    if pos >= 10:
        st.success("Session finished. Thank you. Please close this tab.")
        return
    st.header(f"Comparison {pos + 1} of 10")
    task = data["packs"][person[1]][pos]
    clips = deck.audio(deck.ROOT / "audio", task)
    if not clips:
        st.caption(
            "No complete set of authorized clips. You may use your own licensed player."
        )
    st.write("Rate each statement from 1 (strongly disagree) to 5 (strongly agree).")
    ratings = {}
    with st.form(f"trial_{pos}", border=False):
        for side, path, col in zip(
            ("A", "B"), task["paths"], st.columns(2), strict=True
        ):
            with col:
                st.subheader(f"Bridge {side}")
                for i, song in enumerate(path, 1):
                    label = data["labels"][str(song)]
                    st.text(f"{i}. {label}")
                    if clips:
                        blob, description = clips[song]
                        st.audio(
                            blob,
                            format="audio/mpeg",
                            alt=f"Bridge {side}, track {i}, {label}",
                        )
                        st.text(description)
                ratings[side] = {
                    key: st.segmented_control(
                        f"{side} · {question}",
                        [1, 2, 3, 4, 5],
                        key=f"{pos}_{side}_{key}",
                    )
                    for key, question in results.QUESTIONS.items()
                }
        basis = st.segmented_control(
            "What did you assess?",
            [
                "I listened to both complete sequences",
                "Song information or partial listening",
            ],
            key=f"basis_{pos}",
        )
        pref = st.segmented_control(
            "Which bridge would you choose?", list(results.PREF), key=f"pref_{pos}"
        )
        submit = st.form_submit_button(
            "Next comparison" if pos < 9 else "Finish",
            type="primary",
            key=f"submit_{pos}",
        )
        skip = st.form_submit_button("Skip comparison", key=f"skip_{pos}")
    if st.button("End session now", key="end"):
        st.session_state.study_pos = 10
        st.rerun()
    if submit or skip:
        answer = None
        if not skip:
            answer = {
                **ratings,
                "preference": pref,
                "listened": basis == "I listened to both complete sequences",
            }
            try:
                if basis not in (
                    "I listened to both complete sequences",
                    "Song information or partial listening",
                ):
                    raise ValueError
                results.validate(answer)
            except ValueError:
                st.warning("Please answer every question or skip this comparison.")
                return
        if not preview:
            results.save(results.DB, person, pos, answer)
        st.session_state.study_pos += 1
        st.rerun()
