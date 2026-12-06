from enum import StrEnum


class CustomPydanticErrorTypes(StrEnum):
    """One type per place that raises an error, so that the type alone names the
    problem and the message can be rebuilt from the type and its context. The values
    are part of the public interface: never rename one."""

    entry_validation = "rendercv_entry_validation_error"
    # `other` was shared by every raise site before; nothing raises it anymore.
    other = "rendercv_other_error"
    invalid_yaml = "rendercv_invalid_yaml"
    typst_dimension_invalid = "rendercv_typst_dimension_invalid"
    file_not_found = "rendercv_file_not_found"
    path_not_a_file = "rendercv_path_not_a_file"
    custom_theme_name_invalid = "rendercv_custom_theme_name_invalid"
    custom_theme_folder_not_found = "rendercv_custom_theme_folder_not_found"
    custom_theme_has_no_templates = "rendercv_custom_theme_has_no_templates"
    custom_theme_init_syntax_error = "rendercv_custom_theme_init_syntax_error"
    custom_theme_init_import_error = "rendercv_custom_theme_init_import_error"
    entry_type_not_detected = "rendercv_entry_type_not_detected"
    entry_is_none = "rendercv_entry_is_none"
    entry_not_a_mapping_or_string = "rendercv_entry_not_a_mapping_or_string"
    section_entry_type_not_detected = "rendercv_section_entry_type_not_detected"
    section_not_a_list = "rendercv_section_not_a_list"
    mastodon_username_invalid = "rendercv_mastodon_username_invalid"
    stackoverflow_username_invalid = "rendercv_stackoverflow_username_invalid"
    youtube_username_starts_with_at = "rendercv_youtube_username_starts_with_at"
    orcid_username_invalid = "rendercv_orcid_username_invalid"
    imdb_username_invalid = "rendercv_imdb_username_invalid"
    bluesky_username_invalid = "rendercv_bluesky_username_invalid"
    whatsapp_username_invalid = "rendercv_whatsapp_username_invalid"
    reddit_username_invalid = "rendercv_reddit_username_invalid"
    date_invalid = "rendercv_date_invalid"
    start_date_after_end_date = "rendercv_start_date_after_end_date"
