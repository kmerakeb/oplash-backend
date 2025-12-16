/__reload__/events/     django_browser_reload.views.events      django_browser_reload:events
/about/ django.views.generic.base.TemplateView  about
/accounts/      user_profiles.views.home        user_profiles:home
/accounts/activate/<str:token>/ user_profiles.views.activate_account_view       user_profiles:activate
/accounts/dashboard/    user_profiles.views.dashboard_view      user_profiles:dashboard
/accounts/dj-rest-auth/login/   dj_rest_auth.views.LoginView    user_profiles:rest_login
/accounts/dj-rest-auth/logout/  dj_rest_auth.views.LogoutView   user_profiles:rest_logout
/accounts/dj-rest-auth/password/change/ dj_rest_auth.views.PasswordChangeView   user_profiles:rest_password_change
/accounts/dj-rest-auth/password/reset/  dj_rest_auth.views.PasswordResetView    user_profiles:rest_password_reset
/accounts/dj-rest-auth/password/reset/confirm/  dj_rest_auth.views.PasswordResetConfirmView     user_profiles:rest_password_reset_confirm
/accounts/dj-rest-auth/registration/    dj_rest_auth.registration.views.RegisterView    user_profiles:rest_register
/accounts/dj-rest-auth/registration/account-confirm-email/<key>/        django.views.generic.base.TemplateView  user_profiles:account_confirm_email
/accounts/dj-rest-auth/registration/account-email-verification-sent/    django.views.generic.base.TemplateView  user_profiles:account_email_verification_sent
/accounts/dj-rest-auth/registration/resend-email/       dj_rest_auth.registration.views.ResendEmailVerificationView     user_profiles:rest_resend_email
/accounts/dj-rest-auth/registration/verify-email/       dj_rest_auth.registration.views.VerifyEmailView user_profiles:rest_verify_email
/accounts/dj-rest-auth/user/    dj_rest_auth.views.UserDetailsView      user_profiles:rest_user_details
/accounts/login/        user_profiles.views.user_login  user_profiles:login
/accounts/logout/       user_profiles.views.custom_logout_view  user_profiles:logout
/accounts/password-change/      django.contrib.auth.views.PasswordChangeView    user_profiles:password_change
/accounts/password-change/done/ django.contrib.auth.views.PasswordChangeDoneView        user_profiles:password_change_done
/accounts/password-reset/       django.contrib.auth.views.PasswordResetView     user_profiles:password_reset
/accounts/password-reset/done/  django.contrib.auth.views.PasswordResetDoneView user_profiles:password_reset_done
/accounts/profile/      user_profiles.views.profile_edit_view   user_profiles:profile
/accounts/profile/<str:username>/       user_profiles.views.public_profile_view user_profiles:public_profile
/accounts/reset/<uidb64>/<token>/       django.contrib.auth.views.PasswordResetConfirmView      user_profiles:password_reset_confirm
/accounts/reset/done/   django.contrib.auth.views.PasswordResetCompleteView     user_profiles:password_reset_complete
/accounts/share/article/<uuid:article_id>/      user_profiles.views.share_article       user_profiles:share_article
/accounts/share/exam/<uuid:exam_id>/    user_profiles.views.share_exam  user_profiles:share_exam
/accounts/shared/       user_profiles.views.shared_dashboard    user_profiles:shared_dashboard
/accounts/shared/unshare/<int:shared_id>/       user_profiles.views.unshare_exam        user_profiles:unshare_quiz
/accounts/signup/       user_profiles.views.signup_view user_profiles:signup
/accounts/toggle-follow/        user_profiles.views.toggle_follow       user_profiles:toggle_follow
/accounts/unshare_article/<uuid:shared_id>/     user_profiles.views.unshare_article     user_profiles:unshare_article
/admin/ django.contrib.admin.sites.index        admin:index
/admin/<app_label>/     django.contrib.admin.sites.app_index    admin:app_list
/admin/<url>    django.contrib.admin.sites.catch_all_view
/admin/account/emailaddress/    django.contrib.admin.options.changelist_view    admin:account_emailaddress_changelist
/admin/account/emailaddress/<path:object_id>/   django.views.generic.base.RedirectView
/admin/account/emailaddress/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:account_emailaddress_change
/admin/account/emailaddress/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:account_emailaddress_delete
/admin/account/emailaddress/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:account_emailaddress_history
/admin/account/emailaddress/add/        django.contrib.admin.options.add_view   admin:account_emailaddress_add
/admin/auth/group/      django.contrib.admin.options.changelist_view    admin:auth_group_changelist
/admin/auth/group/<path:object_id>/     django.views.generic.base.RedirectView
/admin/auth/group/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:auth_group_change
/admin/auth/group/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:auth_group_delete
/admin/auth/group/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:auth_group_history
/admin/auth/group/add/  django.contrib.admin.options.add_view   admin:auth_group_add
/admin/authtoken/tokenproxy/    django.contrib.admin.options.changelist_view    admin:authtoken_tokenproxy_changelist
/admin/authtoken/tokenproxy/<path:object_id>/   django.views.generic.base.RedirectView
/admin/authtoken/tokenproxy/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:authtoken_tokenproxy_change
/admin/authtoken/tokenproxy/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:authtoken_tokenproxy_delete
/admin/authtoken/tokenproxy/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:authtoken_tokenproxy_history
/admin/authtoken/tokenproxy/add/        django.contrib.admin.options.add_view   admin:authtoken_tokenproxy_add
/admin/autocomplete/    django.contrib.admin.sites.autocomplete_view    admin:autocomplete
/admin/discussion_forum/forumcategory/  django.contrib.admin.options.changelist_view    admin:discussion_forum_forumcategory_changelist
/admin/discussion_forum/forumcategory/<path:object_id>/ django.views.generic.base.RedirectView
/admin/discussion_forum/forumcategory/<path:object_id>/change/  django.contrib.admin.options.change_view        admin:discussion_forum_forumcategory_change
/admin/discussion_forum/forumcategory/<path:object_id>/delete/  django.contrib.admin.options.delete_view        admin:discussion_forum_forumcategory_delete
/admin/discussion_forum/forumcategory/<path:object_id>/history/ django.contrib.admin.options.history_view       admin:discussion_forum_forumcategory_history
/admin/discussion_forum/forumcategory/add/      django.contrib.admin.options.add_view   admin:discussion_forum_forumcategory_add
/admin/discussion_forum/post/   django.contrib.admin.options.changelist_view    admin:discussion_forum_post_changelist
/admin/discussion_forum/post/<path:object_id>/  django.views.generic.base.RedirectView
/admin/discussion_forum/post/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:discussion_forum_post_change
/admin/discussion_forum/post/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:discussion_forum_post_delete
/admin/discussion_forum/post/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:discussion_forum_post_history
/admin/discussion_forum/post/add/       django.contrib.admin.options.add_view   admin:discussion_forum_post_add
/admin/discussion_forum/postedithistory/        django.contrib.admin.options.changelist_view    admin:discussion_forum_postedithistory_changelist
/admin/discussion_forum/postedithistory/<path:object_id>/       django.views.generic.base.RedirectView
/admin/discussion_forum/postedithistory/<path:object_id>/change/        django.contrib.admin.options.change_view        admin:discussion_forum_postedithistory_change
/admin/discussion_forum/postedithistory/<path:object_id>/delete/        django.contrib.admin.options.delete_view        admin:discussion_forum_postedithistory_delete
/admin/discussion_forum/postedithistory/<path:object_id>/history/       django.contrib.admin.options.history_view       admin:discussion_forum_postedithistory_history
/admin/discussion_forum/postedithistory/add/    django.contrib.admin.options.add_view   admin:discussion_forum_postedithistory_add
/admin/discussion_forum/thread/ django.contrib.admin.options.changelist_view    admin:discussion_forum_thread_changelist
/admin/discussion_forum/thread/<path:object_id>/        django.views.generic.base.RedirectView
/admin/discussion_forum/thread/<path:object_id>/change/ django.contrib.admin.options.change_view        admin:discussion_forum_thread_change
/admin/discussion_forum/thread/<path:object_id>/delete/ django.contrib.admin.options.delete_view        admin:discussion_forum_thread_delete
/admin/discussion_forum/thread/<path:object_id>/history/        django.contrib.admin.options.history_view       admin:discussion_forum_thread_history
/admin/discussion_forum/thread/add/     django.contrib.admin.options.add_view   admin:discussion_forum_thread_add
/admin/discussion_forum/threadsubscription/     django.contrib.admin.options.changelist_view    admin:discussion_forum_threadsubscription_changelist
/admin/discussion_forum/threadsubscription/<path:object_id>/    django.views.generic.base.RedirectView
/admin/discussion_forum/threadsubscription/<path:object_id>/change/     django.contrib.admin.options.change_view        admin:discussion_forum_threadsubscription_change
/admin/discussion_forum/threadsubscription/<path:object_id>/delete/     django.contrib.admin.options.delete_view        admin:discussion_forum_threadsubscription_delete
/admin/discussion_forum/threadsubscription/<path:object_id>/history/    django.contrib.admin.options.history_view       admin:discussion_forum_threadsubscription_history
/admin/discussion_forum/threadsubscription/add/ django.contrib.admin.options.add_view   admin:discussion_forum_threadsubscription_add
/admin/exam_management/exam/    django.contrib.admin.options.changelist_view    admin:exam_management_exam_changelist
/admin/exam_management/exam/<path:object_id>/   django.views.generic.base.RedirectView
/admin/exam_management/exam/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:exam_management_exam_change
/admin/exam_management/exam/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:exam_management_exam_delete
/admin/exam_management/exam/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:exam_management_exam_history
/admin/exam_management/exam/add/        django.contrib.admin.options.add_view   admin:exam_management_exam_add
/admin/exam_management/examquestion/    django.contrib.admin.options.changelist_view    admin:exam_management_examquestion_changelist
/admin/exam_management/examquestion/<path:object_id>/   django.views.generic.base.RedirectView
/admin/exam_management/examquestion/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:exam_management_examquestion_change
/admin/exam_management/examquestion/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:exam_management_examquestion_delete
/admin/exam_management/examquestion/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:exam_management_examquestion_history
/admin/exam_management/examquestion/add/        django.contrib.admin.options.add_view   admin:exam_management_examquestion_add
/admin/exam_management/sharedexam/      django.contrib.admin.options.changelist_view    admin:exam_management_sharedexam_changelist
/admin/exam_management/sharedexam/<path:object_id>/     django.views.generic.base.RedirectView
/admin/exam_management/sharedexam/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:exam_management_sharedexam_change
/admin/exam_management/sharedexam/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:exam_management_sharedexam_delete
/admin/exam_management/sharedexam/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:exam_management_sharedexam_history
/admin/exam_management/sharedexam/add/  django.contrib.admin.options.add_view   admin:exam_management_sharedexam_add
/admin/jsi18n/  django.contrib.admin.sites.i18n_javascript      admin:jsi18n
/admin/learning/learningitem/   django.contrib.admin.options.changelist_view    admin:learning_learningitem_changelist
/admin/learning/learningitem/<path:object_id>/  django.views.generic.base.RedirectView
/admin/learning/learningitem/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:learning_learningitem_change
/admin/learning/learningitem/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:learning_learningitem_delete
/admin/learning/learningitem/<path:object_id>/generate-audio/   learning.admin.generate_audio_view      admin:learningitem-generate-audio
/admin/learning/learningitem/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:learning_learningitem_history
/admin/learning/learningitem/add/       django.contrib.admin.options.add_view   admin:learning_learningitem_add
/admin/learning/learningprogress/       django.contrib.admin.options.changelist_view    admin:learning_learningprogress_changelist
/admin/learning/learningprogress/<path:object_id>/      django.views.generic.base.RedirectView
/admin/learning/learningprogress/<path:object_id>/change/       django.contrib.admin.options.change_view        admin:learning_learningprogress_change
/admin/learning/learningprogress/<path:object_id>/delete/       django.contrib.admin.options.delete_view        admin:learning_learningprogress_delete
/admin/learning/learningprogress/<path:object_id>/history/      django.contrib.admin.options.history_view       admin:learning_learningprogress_history
/admin/learning/learningprogress/add/   django.contrib.admin.options.add_view   admin:learning_learningprogress_add
/admin/learning/pronunciationattempt/   django.contrib.admin.options.changelist_view    admin:learning_pronunciationattempt_changelist
/admin/learning/pronunciationattempt/<path:object_id>/  django.views.generic.base.RedirectView
/admin/learning/pronunciationattempt/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:learning_pronunciationattempt_change
/admin/learning/pronunciationattempt/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:learning_pronunciationattempt_delete
/admin/learning/pronunciationattempt/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:learning_pronunciationattempt_history
/admin/learning/pronunciationattempt/add/       django.contrib.admin.options.add_view   admin:learning_pronunciationattempt_add
/admin/learning/topic/  django.contrib.admin.options.changelist_view    admin:learning_topic_changelist
/admin/learning/topic/<path:object_id>/ django.views.generic.base.RedirectView
/admin/learning/topic/<path:object_id>/change/  django.contrib.admin.options.change_view        admin:learning_topic_change
/admin/learning/topic/<path:object_id>/delete/  django.contrib.admin.options.delete_view        admin:learning_topic_delete
/admin/learning/topic/<path:object_id>/history/ django.contrib.admin.options.history_view       admin:learning_topic_history
/admin/learning/topic/add/      django.contrib.admin.options.add_view   admin:learning_topic_add
/admin/learning/voicesubmission/        django.contrib.admin.options.changelist_view    admin:learning_voicesubmission_changelist
/admin/learning/voicesubmission/<path:object_id>/       django.views.generic.base.RedirectView
/admin/learning/voicesubmission/<path:object_id>/change/        django.contrib.admin.options.change_view        admin:learning_voicesubmission_change
/admin/learning/voicesubmission/<path:object_id>/delete/        django.contrib.admin.options.delete_view        admin:learning_voicesubmission_delete
/admin/learning/voicesubmission/<path:object_id>/history/       django.contrib.admin.options.history_view       admin:learning_voicesubmission_history
/admin/learning/voicesubmission/add/    django.contrib.admin.options.add_view   admin:learning_voicesubmission_add
/admin/login/   django.contrib.admin.sites.login        admin:login
/admin/logout/  django.contrib.admin.sites.logout       admin:logout
/admin/notebook_generator/notebookarticle/      django.contrib.admin.options.changelist_view    admin:notebook_generator_notebookarticle_changelist
/admin/notebook_generator/notebookarticle/<path:object_id>/     django.views.generic.base.RedirectView
/admin/notebook_generator/notebookarticle/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:notebook_generator_notebookarticle_change
/admin/notebook_generator/notebookarticle/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:notebook_generator_notebookarticle_delete
/admin/notebook_generator/notebookarticle/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:notebook_generator_notebookarticle_history
/admin/notebook_generator/notebookarticle/add/  django.contrib.admin.options.add_view   admin:notebook_generator_notebookarticle_add
/admin/password_change/ django.contrib.admin.sites.password_change      admin:password_change
/admin/password_change/done/    django.contrib.admin.sites.password_change_done admin:password_change_done
/admin/quiz_core/category/      django.contrib.admin.options.changelist_view    admin:quiz_core_category_changelist
/admin/quiz_core/category/<path:object_id>/     django.views.generic.base.RedirectView
/admin/quiz_core/category/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:quiz_core_category_change
/admin/quiz_core/category/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:quiz_core_category_delete
/admin/quiz_core/category/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:quiz_core_category_history
/admin/quiz_core/category/add/  django.contrib.admin.options.add_view   admin:quiz_core_category_add
/admin/quiz_core/essayquestion/ django.contrib.admin.options.changelist_view    admin:quiz_core_essayquestion_changelist
/admin/quiz_core/essayquestion/<path:object_id>/        django.views.generic.base.RedirectView
/admin/quiz_core/essayquestion/<path:object_id>/change/ django.contrib.admin.options.change_view        admin:quiz_core_essayquestion_change
/admin/quiz_core/essayquestion/<path:object_id>/delete/ django.contrib.admin.options.delete_view        admin:quiz_core_essayquestion_delete
/admin/quiz_core/essayquestion/<path:object_id>/history/        django.contrib.admin.options.history_view       admin:quiz_core_essayquestion_history
/admin/quiz_core/essayquestion/add/     django.contrib.admin.options.add_view   admin:quiz_core_essayquestion_add
/admin/quiz_core/imagelabelquestion/    django.contrib.admin.options.changelist_view    admin:quiz_core_imagelabelquestion_changelist
/admin/quiz_core/imagelabelquestion/<path:object_id>/   django.views.generic.base.RedirectView
/admin/quiz_core/imagelabelquestion/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:quiz_core_imagelabelquestion_change
/admin/quiz_core/imagelabelquestion/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:quiz_core_imagelabelquestion_delete
/admin/quiz_core/imagelabelquestion/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:quiz_core_imagelabelquestion_history
/admin/quiz_core/imagelabelquestion/add/        django.contrib.admin.options.add_view   admin:quiz_core_imagelabelquestion_add
/admin/quiz_core/imageselectquestion/   django.contrib.admin.options.changelist_view    admin:quiz_core_imageselectquestion_changelist
/admin/quiz_core/imageselectquestion/<path:object_id>/  django.views.generic.base.RedirectView
/admin/quiz_core/imageselectquestion/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:quiz_core_imageselectquestion_change
/admin/quiz_core/imageselectquestion/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:quiz_core_imageselectquestion_delete
/admin/quiz_core/imageselectquestion/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:quiz_core_imageselectquestion_history
/admin/quiz_core/imageselectquestion/add/       django.contrib.admin.options.add_view   admin:quiz_core_imageselectquestion_add
/admin/quiz_core/matchingquestion/      django.contrib.admin.options.changelist_view    admin:quiz_core_matchingquestion_changelist
/admin/quiz_core/matchingquestion/<path:object_id>/     django.views.generic.base.RedirectView
/admin/quiz_core/matchingquestion/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:quiz_core_matchingquestion_change
/admin/quiz_core/matchingquestion/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:quiz_core_matchingquestion_delete
/admin/quiz_core/matchingquestion/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:quiz_core_matchingquestion_history
/admin/quiz_core/matchingquestion/add/  django.contrib.admin.options.add_view   admin:quiz_core_matchingquestion_add
/admin/quiz_core/multiplechoicequestion/        django.contrib.admin.options.changelist_view    admin:quiz_core_multiplechoicequestion_changelist
/admin/quiz_core/multiplechoicequestion/<path:object_id>/       django.views.generic.base.RedirectView
/admin/quiz_core/multiplechoicequestion/<path:object_id>/change/        django.contrib.admin.options.change_view        admin:quiz_core_multiplechoicequestion_change
/admin/quiz_core/multiplechoicequestion/<path:object_id>/delete/        django.contrib.admin.options.delete_view        admin:quiz_core_multiplechoicequestion_delete
/admin/quiz_core/multiplechoicequestion/<path:object_id>/history/       django.contrib.admin.options.history_view       admin:quiz_core_multiplechoicequestion_history
/admin/quiz_core/multiplechoicequestion/add/    django.contrib.admin.options.add_view   admin:quiz_core_multiplechoicequestion_add
/admin/quiz_core/orderingquestion/      django.contrib.admin.options.changelist_view    admin:quiz_core_orderingquestion_changelist
/admin/quiz_core/orderingquestion/<path:object_id>/     django.views.generic.base.RedirectView
/admin/quiz_core/orderingquestion/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:quiz_core_orderingquestion_change
/admin/quiz_core/orderingquestion/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:quiz_core_orderingquestion_delete
/admin/quiz_core/orderingquestion/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:quiz_core_orderingquestion_history
/admin/quiz_core/orderingquestion/add/  django.contrib.admin.options.add_view   admin:quiz_core_orderingquestion_add
/admin/quiz_core/subcategory/   django.contrib.admin.options.changelist_view    admin:quiz_core_subcategory_changelist
/admin/quiz_core/subcategory/<path:object_id>/  django.views.generic.base.RedirectView
/admin/quiz_core/subcategory/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:quiz_core_subcategory_change
/admin/quiz_core/subcategory/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:quiz_core_subcategory_delete
/admin/quiz_core/subcategory/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:quiz_core_subcategory_history
/admin/quiz_core/subcategory/add/       django.contrib.admin.options.add_view   admin:quiz_core_subcategory_add
/admin/quiz_core/tag/   django.contrib.admin.options.changelist_view    admin:quiz_core_tag_changelist
/admin/quiz_core/tag/<path:object_id>/  django.views.generic.base.RedirectView
/admin/quiz_core/tag/<path:object_id>/change/   django.contrib.admin.options.change_view        admin:quiz_core_tag_change
/admin/quiz_core/tag/<path:object_id>/delete/   django.contrib.admin.options.delete_view        admin:quiz_core_tag_delete
/admin/quiz_core/tag/<path:object_id>/history/  django.contrib.admin.options.history_view       admin:quiz_core_tag_history
/admin/quiz_core/tag/add/       django.contrib.admin.options.add_view   admin:quiz_core_tag_add
/admin/quiz_core/truefalsequestion/     django.contrib.admin.options.changelist_view    admin:quiz_core_truefalsequestion_changelist
/admin/quiz_core/truefalsequestion/<path:object_id>/    django.views.generic.base.RedirectView
/admin/quiz_core/truefalsequestion/<path:object_id>/change/     django.contrib.admin.options.change_view        admin:quiz_core_truefalsequestion_change
/admin/quiz_core/truefalsequestion/<path:object_id>/delete/     django.contrib.admin.options.delete_view        admin:quiz_core_truefalsequestion_delete
/admin/quiz_core/truefalsequestion/<path:object_id>/history/    django.contrib.admin.options.history_view       admin:quiz_core_truefalsequestion_history
/admin/quiz_core/truefalsequestion/add/ django.contrib.admin.options.add_view   admin:quiz_core_truefalsequestion_add
/admin/r/<path:content_type_id>/<path:object_id>/       django.contrib.contenttypes.views.shortcut      admin:view_on_site
/admin/resources/article/       django.contrib.admin.options.changelist_view    admin:resources_article_changelist
/admin/resources/article/<path:object_id>/      django.views.generic.base.RedirectView
/admin/resources/article/<path:object_id>/change/       django.contrib.admin.options.change_view        admin:resources_article_change
/admin/resources/article/<path:object_id>/delete/       django.contrib.admin.options.delete_view        admin:resources_article_delete
/admin/resources/article/<path:object_id>/history/      django.contrib.admin.options.history_view       admin:resources_article_history
/admin/resources/article/add/   django.contrib.admin.options.add_view   admin:resources_article_add
/admin/resources/sharedarticle/ django.contrib.admin.options.changelist_view    admin:resources_sharedarticle_changelist
/admin/resources/sharedarticle/<path:object_id>/        django.views.generic.base.RedirectView
/admin/resources/sharedarticle/<path:object_id>/change/ django.contrib.admin.options.change_view        admin:resources_sharedarticle_change
/admin/resources/sharedarticle/<path:object_id>/delete/ django.contrib.admin.options.delete_view        admin:resources_sharedarticle_delete
/admin/resources/sharedarticle/<path:object_id>/history/        django.contrib.admin.options.history_view       admin:resources_sharedarticle_history
/admin/resources/sharedarticle/add/     django.contrib.admin.options.add_view   admin:resources_sharedarticle_add
/admin/resources/training/      django.contrib.admin.options.changelist_view    admin:resources_training_changelist
/admin/resources/training/<path:object_id>/     django.views.generic.base.RedirectView
/admin/resources/training/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:resources_training_change
/admin/resources/training/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:resources_training_delete
/admin/resources/training/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:resources_training_history
/admin/resources/training/add/  django.contrib.admin.options.add_view   admin:resources_training_add
/admin/resources/trainingcompletion/    django.contrib.admin.options.changelist_view    admin:resources_trainingcompletion_changelist
/admin/resources/trainingcompletion/<path:object_id>/   django.views.generic.base.RedirectView
/admin/resources/trainingcompletion/<path:object_id>/change/    django.contrib.admin.options.change_view        admin:resources_trainingcompletion_change
/admin/resources/trainingcompletion/<path:object_id>/delete/    django.contrib.admin.options.delete_view        admin:resources_trainingcompletion_delete
/admin/resources/trainingcompletion/<path:object_id>/history/   django.contrib.admin.options.history_view       admin:resources_trainingcompletion_history
/admin/resources/trainingcompletion/add/        django.contrib.admin.options.add_view   admin:resources_trainingcompletion_add
/admin/sites/site/      django.contrib.admin.options.changelist_view    admin:sites_site_changelist
/admin/sites/site/<path:object_id>/     django.views.generic.base.RedirectView
/admin/sites/site/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:sites_site_change
/admin/sites/site/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:sites_site_delete
/admin/sites/site/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:sites_site_history
/admin/sites/site/add/  django.contrib.admin.options.add_view   admin:sites_site_add
/admin/socialaccount/socialaccount/     django.contrib.admin.options.changelist_view    admin:socialaccount_socialaccount_changelist
/admin/socialaccount/socialaccount/<path:object_id>/    django.views.generic.base.RedirectView
/admin/socialaccount/socialaccount/<path:object_id>/change/     django.contrib.admin.options.change_view        admin:socialaccount_socialaccount_change
/admin/socialaccount/socialaccount/<path:object_id>/delete/     django.contrib.admin.options.delete_view        admin:socialaccount_socialaccount_delete
/admin/socialaccount/socialaccount/<path:object_id>/history/    django.contrib.admin.options.history_view       admin:socialaccount_socialaccount_history
/admin/socialaccount/socialaccount/add/ django.contrib.admin.options.add_view   admin:socialaccount_socialaccount_add
/admin/socialaccount/socialapp/ django.contrib.admin.options.changelist_view    admin:socialaccount_socialapp_changelist
/admin/socialaccount/socialapp/<path:object_id>/        django.views.generic.base.RedirectView
/admin/socialaccount/socialapp/<path:object_id>/change/ django.contrib.admin.options.change_view        admin:socialaccount_socialapp_change
/admin/socialaccount/socialapp/<path:object_id>/delete/ django.contrib.admin.options.delete_view        admin:socialaccount_socialapp_delete
/admin/socialaccount/socialapp/<path:object_id>/history/        django.contrib.admin.options.history_view       admin:socialaccount_socialapp_history
/admin/socialaccount/socialapp/add/     django.contrib.admin.options.add_view   admin:socialaccount_socialapp_add
/admin/socialaccount/socialtoken/       django.contrib.admin.options.changelist_view    admin:socialaccount_socialtoken_changelist
/admin/socialaccount/socialtoken/<path:object_id>/      django.views.generic.base.RedirectView
/admin/socialaccount/socialtoken/<path:object_id>/change/       django.contrib.admin.options.change_view        admin:socialaccount_socialtoken_change
/admin/socialaccount/socialtoken/<path:object_id>/delete/       django.contrib.admin.options.delete_view        admin:socialaccount_socialtoken_delete
/admin/socialaccount/socialtoken/<path:object_id>/history/      django.contrib.admin.options.history_view       admin:socialaccount_socialtoken_history
/admin/socialaccount/socialtoken/add/   django.contrib.admin.options.add_view   admin:socialaccount_socialtoken_add
/admin/taggit/tag/      django.contrib.admin.options.changelist_view    admin:taggit_tag_changelist
/admin/taggit/tag/<path:object_id>/     django.views.generic.base.RedirectView
/admin/taggit/tag/<path:object_id>/change/      django.contrib.admin.options.change_view        admin:taggit_tag_change
/admin/taggit/tag/<path:object_id>/delete/      django.contrib.admin.options.delete_view        admin:taggit_tag_delete
/admin/taggit/tag/<path:object_id>/history/     django.contrib.admin.options.history_view       admin:taggit_tag_history
/admin/taggit/tag/add/  django.contrib.admin.options.add_view   admin:taggit_tag_add
/admin/taggit/tag/merge-tags/   taggit.admin.merge_tags_view    admin:taggit_tag_merge_tags
/admin/user_profiles/badge/     django.contrib.admin.options.changelist_view    admin:user_profiles_badge_changelist
/admin/user_profiles/badge/<path:object_id>/    django.views.generic.base.RedirectView
/admin/user_profiles/badge/<path:object_id>/change/     django.contrib.admin.options.change_view        admin:user_profiles_badge_change
/admin/user_profiles/badge/<path:object_id>/delete/     django.contrib.admin.options.delete_view        admin:user_profiles_badge_delete
/admin/user_profiles/badge/<path:object_id>/history/    django.contrib.admin.options.history_view       admin:user_profiles_badge_history
/admin/user_profiles/badge/add/ django.contrib.admin.options.add_view   admin:user_profiles_badge_add
/admin/user_profiles/customuser/        django.contrib.admin.options.changelist_view    admin:user_profiles_customuser_changelist
/admin/user_profiles/customuser/<id>/password/  django.contrib.auth.admin.user_change_password  admin:auth_user_password_change
/admin/user_profiles/customuser/<path:object_id>/       django.views.generic.base.RedirectView
/admin/user_profiles/customuser/<path:object_id>/change/        django.contrib.admin.options.change_view        admin:user_profiles_customuser_change
/admin/user_profiles/customuser/<path:object_id>/delete/        django.contrib.admin.options.delete_view        admin:user_profiles_customuser_delete
/admin/user_profiles/customuser/<path:object_id>/history/       django.contrib.admin.options.history_view       admin:user_profiles_customuser_history
/admin/user_profiles/customuser/add/    django.contrib.auth.admin.add_view      admin:user_profiles_customuser_add
/admin/user_profiles/userprofile/       django.contrib.admin.options.changelist_view    admin:user_profiles_userprofile_changelist
/admin/user_profiles/userprofile/<path:object_id>/      django.views.generic.base.RedirectView
/admin/user_profiles/userprofile/<path:object_id>/change/       django.contrib.admin.options.change_view        admin:user_profiles_userprofile_change
/admin/user_profiles/userprofile/<path:object_id>/delete/       django.contrib.admin.options.delete_view        admin:user_profiles_userprofile_delete
/admin/user_profiles/userprofile/<path:object_id>/history/      django.contrib.admin.options.history_view       admin:user_profiles_userprofile_history
/admin/user_profiles/userprofile/add/   django.contrib.admin.options.add_view   admin:user_profiles_userprofile_add
/analytics/activity/    data_analytics.views.activity_timeline  data_analytics:activity_timeline
/analytics/articles/    data_analytics.views.article_analytics  data_analytics:article_analytics
/analytics/badges/      data_analytics.views.badge_analytics    data_analytics:badge_analytics
/analytics/dashboard/   data_analytics.views.dashboard_tabs     data_analytics:dashboard_tabs
/analytics/exams/       data_analytics.views.exam_analytics     data_analytics:exam_analytics
/analytics/nudges/      data_analytics.views.nudge_analytics    data_analytics:nudge_analytics
/analytics/overview/    data_analytics.views.overview_dashboard data_analytics:overview_dashboard
/analytics/questions/   data_analytics.views.question_analytics data_analytics:question_analytics
/analytics/training/    data_analytics.views.training_analytics data_analytics:training_analytics
/analytics/users/       data_analytics.views.user_analytics     data_analytics:user_analytics
/api/auth/login/        dj_rest_auth.views.LoginView    rest_login
/api/auth/logout/       dj_rest_auth.views.LogoutView   rest_logout
/api/auth/password/change/      dj_rest_auth.views.PasswordChangeView   rest_password_change
/api/auth/password/reset/       dj_rest_auth.views.PasswordResetView    rest_password_reset
/api/auth/password/reset/confirm/       dj_rest_auth.views.PasswordResetConfirmView     rest_password_reset_confirm
/api/auth/registration/ dj_rest_auth.registration.views.RegisterView    rest_register
/api/auth/registration/account-confirm-email/<key>/     django.views.generic.base.TemplateView  account_confirm_email
/api/auth/registration/account-email-verification-sent/ django.views.generic.base.TemplateView  account_email_verification_sent
/api/auth/registration/resend-email/    dj_rest_auth.registration.views.ResendEmailVerificationView     rest_resend_email
/api/auth/registration/verify-email/    dj_rest_auth.registration.views.VerifyEmailView rest_verify_email
/api/auth/user/ dj_rest_auth.views.UserDetailsView      rest_user_details
/api/user/      rest_framework.routers.APIRootView      api-root
/api/user/<drf_format_suffix:format>    rest_framework.routers.APIRootView      api-root
/api/user/badges/       user_profiles.views_api.BadgeViewSet    badge-list
/api/user/badges/<pk>/  user_profiles.views_api.BadgeViewSet    badge-detail
/api/user/badges/<pk>\.<format>/        user_profiles.views_api.BadgeViewSet    badge-detail
/api/user/badges\.<format>/     user_profiles.views_api.BadgeViewSet    badge-list
/api/user/follow-toggle/        user_profiles.views_api.FollowToggleAPIView     follow-toggle
/api/user/followers/    user_profiles.views_api.FollowersListAPIView    followers
/api/user/following/    user_profiles.views_api.FollowingListAPIView    following
/api/user/me/   user_profiles.views_api.UserProfileView profile-detail
/api/user/user/<str:username>/  user_profiles.views_api.PublicUserProfileView   public-user-profile
/ckeditor/browse/       ckeditor_uploader.views.browse  ckeditor_browse
/ckeditor/upload/       ckeditor_uploader.views.ImageUploadView ckeditor_upload
/dj-rest-auth/login/    dj_rest_auth.views.LoginView    rest_login
/dj-rest-auth/logout/   dj_rest_auth.views.LogoutView   rest_logout
/dj-rest-auth/password/change/  dj_rest_auth.views.PasswordChangeView   rest_password_change
/dj-rest-auth/password/reset/   dj_rest_auth.views.PasswordResetView    rest_password_reset
/dj-rest-auth/password/reset/confirm/   dj_rest_auth.views.PasswordResetConfirmView     rest_password_reset_confirm
/dj-rest-auth/registration/     dj_rest_auth.registration.views.RegisterView    rest_register
/dj-rest-auth/registration/account-confirm-email/<key>/ django.views.generic.base.TemplateView  account_confirm_email
/dj-rest-auth/registration/account-email-verification-sent/     django.views.generic.base.TemplateView  account_email_verification_sent
/dj-rest-auth/registration/resend-email/        dj_rest_auth.registration.views.ResendEmailVerificationView     rest_resend_email
/dj-rest-auth/registration/verify-email/        dj_rest_auth.registration.views.VerifyEmailView rest_verify_email
/dj-rest-auth/user/     dj_rest_auth.views.UserDetailsView      rest_user_details
/exams/all_attempts/    exam_management.views.exam_attempt_list exam_management:exam_attempt_list
/exams/article/delete/<int:article_id>/ exam_management.views.article_delete_view       exam_management:article_delete
/exams/attempt/<uuid:attempt_id>/delete/        exam_management.views.delete_attempt    exam_management:delete_attempt
/exams/attempts/        exam_management.views.attempt_list      exam_management:attempt_list
/exams/exam/<uuid:exam_id>/<slug:slug>/question/<int:question_index>/   exam_management.views.exam_start        exam_management:exam_start
/exams/exam/<uuid:exam_id>/<slug:slug>/results/ exam_management.views.exam_results      exam_management:exam_results
/exams/exam/<uuid:exam_id>/<slug:slug>/results/<uuid:attempt_id>/       exam_management.views.exam_results      exam_management:exam_results_by_id
/exams/exam/<uuid:exam_id>/<slug:slug>/submit/  exam_management.views.submit_exam       exam_management:submit_exam
/exams/exams/   exam_management.views.exam_list exam_management:exam_list
/exams/exams/<uuid:exam_id>/publish/    exam_management.views.publish_exam      exam_management:publish_exam
/exams/quiz/delete/<uuid:quiz_id>/      exam_management.views.quiz_delete_view  exam_management:quiz_delete
/exams/redirect_latest_attempts/        exam_management.views.redirect_to_latest_attempts       exam_management:redirect_to_latest_attempts
/exams/results/<uuid:attempt_id>/       exam_management.views.exam_results_by_attempt   exam_management:exam_results_by_attempt
/forum/ discussion_forum.views.forum_home_view  discussion_forum:forum_home
/forum/categories/      discussion_forum.views.category_list_view       discussion_forum:category_list
/forum/categories/<slug:slug>/  discussion_forum.views.category_detail_view     discussion_forum:category_detail
/forum/post/<int:post_id>/like/ discussion_forum.views.like_post        discussion_forum:like_post
/forum/post/<int:post_id>/like/ discussion_forum.views.toggle_like      discussion_forum:post_toggle_like
/forum/posts/<uuid:post_id>/delete/     discussion_forum.views.post_delete_view discussion_forum:post_delete
/forum/posts/<uuid:post_id>/edit/       discussion_forum.views.post_edit_view   discussion_forum:post_edit
/forum/thread/<slug:slug>/change_status/        discussion_forum.views.thread_change_status_view        discussion_forum:thread_change_status
/forum/threads/ discussion_forum.views.thread_list_view discussion_forum:thread_list
/forum/threads/<slug:slug>/     discussion_forum.views.thread_detail_view       discussion_forum:thread_detail
/forum/threads/<slug:slug>/subscribe/   discussion_forum.views.thread_subscribe_view    discussion_forum:thread_subscribe
/forum/threads/<slug:slug>/unsubscribe/ discussion_forum.views.thread_unsubscribe_view  discussion_forum:thread_unsubscribe
/forum/threads/create/  discussion_forum.views.thread_create_view       discussion_forum:thread_create
/generator/api/ question_generator.views.generate_question_api  question_generator:generate_question_api
/generator/form/        question_generator.views.generate_question_form question_generator:generate_question_form
/generator/save/        question_generator.views.save_generated_question        question_generator:save_generated_question
/i18n/setlang/  django.views.i18n.set_language  set_language
/learn/ learning.views.learning_home    learning:home
/learn/asr/transcribe/<uuid:item_id>/   learning.views.handle_recording_submission      learning:transcribe_audio
/learn/compare-pronunciation/<uuid:item_id>/    learning.views.compare_pronunciation    learning:compare_pronunciation
/learn/favorites/       learning.views.favorite_list    learning:favorite_list
/learn/learning/<uuid:category_id>/<uuid:subcategory_id>/<uuid:topic_id>/<int:item_index>/      learning.views.learning_viewlearning:learning_view
/learn/subcategory/<uuid:category_id>/<uuid:subcategory_id>/topics/     learning.views.subcategory_topics_view  learning:subcategory_topics
/learn/toggle-favorite/ learning.views.toggle_favorite  learning:toggle_favorite
/learning-path/ learning_paths.views.learning_path_list learning_path:list
/learning-path/<int:pk>/        learning_paths.views.LearningPathDetailView     learning_path:detail
/learning-path/complete/<int:training_id>/      learning_paths.views.mark_training_complete     learning_path:mark_training_complete
/media/<path>   django.views.static.serve
/notebooks/     notebook_generator.views.generate_notebook      notebook_generator:generate_notebook
/notebooks/articles/    notebook_generator.views.notebook_list  notebook_generator:notebook_list
/notebooks/articles/<uuid:article_id>/  notebook_generator.views.view_notebook  notebook_generator:view_notebook
/notebooks/articles/<uuid:article_id>/delete/   notebook_generator.views.delete_notebook        notebook_generator:delete_notebook
/notebooks/save/        notebook_generator.views.save_notebook  notebook_generator:save_notebook
/notifications/ notifications.views.notification_list_view      notifications:notification_list
/notifications/ws/notifications/        notifications.consumers.NotificationConsumer
/quiz/  quiz_core.views.quiz_landing_page       quiz_core:landing_page
/quiz/generate-question-api/    quiz_core.views.generate_question_api   quiz_core:generate-question-api
/quiz/generate-question-form/   quiz_core.views.generate_question_form  quiz_core:generate-question-form
/quiz/save-generated-question/  quiz_core.views.save_generated_question quiz_core:save-generated-question
/recommendations/recommender/   ai_recommender.views.recommendations_view       ai_recommender:dashboard
/research/      research.views.overview research_home
/research/contribute/   research.views.contributor_guidelines   research_contribute
/research/get-involved/ research.views.get_involved     research_get_involved
/research/papers/       research.views.papers   research_papers
/research/partners/     research.views.partners research_partners
/research/projects/     research.views.projects research_projects
/research/resources/    research.views.resources        research_resources
/resources/api/ resources.views.generate_article_api    resources:generate_article_api
/resources/articles/    resources.views.article_list    resources:article_list
/resources/articles/<uuid:pk>/  resources.views.article_detail  resources:article_detail
/resources/form/        resources.views.generate_article_form   resources:generate_article_form
/resources/save/        resources.views.save_generated_article  resources:save_generated_article
/resources/trainings/   resources.views.training_list   resources:training_list
/resources/trainings/   resources.views.training_list   resources:training_list
/resources/trainings/<int:pk>/  resources.views.training_detail resources:training_detail
/resources/trainings/<int:pk>/  resources.views.training_detail resources:training_detail
/tutor  ai_tutor.views.session_list     ai_tutor:session_list
/tutorapi/respond/      ai_tutor.views.ai_respond_api   ai_tutor:ai_respond_api
/tutorexam/<uuid:exam_id>/edit/ ai_tutor.views.edit_exam        ai_tutor:edit_exam
/tutorquiz/<uuid:quiz_uuid>/save/       ai_tutor.views.save_quiz_to_library     ai_tutor:save_quiz_to_library
/tutorquiz/<uuid:uuid>/delete/  ai_tutor.views.delete_quiz      ai_tutor:delete_quiz
/tutorquiz/followup/<str:topic>/        ai_tutor.views.quiz_followup    ai_tutor:quiz_followup
/tutorsession/<uuid:session_uuid>/      ai_tutor.views.tutor_chat       ai_tutor:tutor_chat
/tutorsession/<uuid:session_uuid>/quiz/ ai_tutor.views.generate_quiz    ai_tutor:generate_quiz
/tutorsession/<uuid:session_uuid>/summary/      ai_tutor.views.generate_summary ai_tutor:generate_summary
/tutorsession/<uuid:uuid>/delete/       ai_tutor.views.delete_session   ai_tutor:delete_session
/tutorspeak-text/       ai_tutor.views.speak_text       ai_tutor:speak_text
/tutorstart/    ai_tutor.views.start_session    ai_tutor:start_session
/tutortranscribe-audio/ ai_tutor.views.transcribe_audio ai_tutor:transcribe_audio

# ############### EndPoints ############

# 🔐 Authentication (via dj-rest-auth)

All under /api/auth/ and /dj-rest-auth/:

POST /api/auth/login/ – Log in

POST /api/auth/logout/ – Log out

POST /api/auth/password/change/ – Change password

POST /api/auth/password/reset/ – Request password reset

POST /api/auth/password/reset/confirm/ – Confirm reset

POST /api/auth/registration/ – Register

GET /api/auth/user/ – Current user info

# 👤 User Profile API

Under /api/user/:

GET /api/user/me/ – Current user's profile

GET /api/user/followers/ – List of followers

GET /api/user/following/ – Who the user follows

POST /api/user/follow-toggle/ – Toggle following

GET /api/user/user/<username>/ – Public profile

GET|POST /api/user/badges/ – List/create badges

GET|PUT|DELETE /api/user/badges/<pk>/ – Badge detail

# 📊 Analytics

Under /analytics/:

/analytics/overview/ – Dashboard overview

/analytics/users/, /exams/, /articles/, etc. – Section-specific analytics (badges, nudges, training, etc.)

# 📝 Exams & Quizzes

Under /exams/ and /quiz/:

Start/view/submit exams and quizzes

Delete attempts or results

/quiz/generate-question-api/ – Generate a quiz question (AI)

/quiz/save-generated-question/ – Save it

# 🧠 AI Tutor

Under /tutor, /tutorapi, /tutorsession/, etc.:

/tutorapi/respond/ – AI tutor chat API

/tutorsession/<session_uuid>/ – Tutor session view

/tutorsession/<session_uuid>/quiz/ – Generate quiz for session

/tutorsession/<session_uuid>/summary/ – Summary generation

/tutorstart/ – Start new tutor session

# 🧪 Question Generator

Under /generator/:

/generate-question-api/

/generate-question-form/

/save-generated-question/

# 📚 Resources

Under /resources/:

/api/ – Generate article API

/articles/ – Article list/detail

/form/, /save/ – Generate and save article

/trainings/ – Trainings list and detail

# 📓 Notebook Generator

Under /notebooks/:

Generate/view/save/delete notebooks

/articles/<article_id>/ – Notebook detail per article

# 🧑‍🤝‍🧑 User Profiles (HTML views)

Under /accounts/:

Login/logout/signup

Profile views/edit

Email verification

Share/unshare articles and exams

# 📢 Notifications

/notifications/ – Notification list

/notifications/ws/notifications/ – WebSocket endpoint

# 💬 Discussion Forum

Under /forum/:

Categories, threads, posts

Like/toggle like

Subscribe/unsubscribe to threads

# 🔬 Research

/research/overview/, /get-involved/, /papers/, etc.

✅ Key Root API Prefixes:

/api/ – Main API root

/api/auth/ – Auth via DRF + dj-rest-auth

/api/user/ – Profile and social features