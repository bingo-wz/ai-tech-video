.PHONY: test validate-skill check

test:
	python -m unittest discover -s tests -v

validate-skill:
	python /root/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/ai-tech-video

check: test validate-skill
